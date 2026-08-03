import asyncio
import aiohttp
from types import TracebackType
from typing import TypedDict
from urllib.parse import urlsplit, urljoin
from bs4 import BeautifulSoup, Tag


class PageData(TypedDict):
    url: str
    heading: str
    first_paragraph: str
    outgoing_links: list[str]
    image_urls: list[str]


def normalize_url(url: str) -> str:
    """Returns a the `netloc` and `path` of the given url, stripping any trailing '`/`'"""

    split_result = urlsplit(url)
    full_path = f"{split_result.netloc}{split_result.path}"
    return full_path.rstrip("/").lower()


def get_heading_from_html(html: str) -> str:
    """Returns the text content of the `<h1>` tag if present,
    or the `<h2>` tag as a fallback. Returns an empty string
    if neither tag is found."""

    soup = BeautifulSoup(html, "html.parser")
    h_tag = soup.find("h1") or soup.find("h2")
    return h_tag.get_text(strip=True) if isinstance(h_tag, Tag) else ""


def get_first_paragraph_from_html(html: str) -> str:
    """Returns the text content of the first `<p>` tag within the `<main>` tag if present,
    or the first `<p>` tag as a fallback. If no `<p>` tag is found returns an empty string."""

    soup = BeautifulSoup(html, "html.parser")
    main_section = soup.find("main")
    if isinstance(main_section, Tag):
        first_p = main_section.find("p")
    else:
        first_p = soup.find("p")

    return first_p.get_text(strip=True) if isinstance(first_p, Tag) else ""


def get_urls_from_html(html: str, base_url: str) -> list[str]:
    """Returns an un-normalized list of all the URLs found within the HTML, and an error if one occurs.
    Prepends `base_url` if relative link."""
    urls = []
    soup = BeautifulSoup(html, "html.parser")
    p_tags = soup.find_all("a")
    for tag in p_tags:
        link = tag.get("href")
        if link:
            urls.append(urljoin(base_url, link))

    return urls


def get_images_from_html(html: str, base_url: str) -> list[str]:
    """Returns an un-normalized list of all image URLs fround within the HTML, and an error if one occurs.
    Prepends `base_url` if relative link."""
    image_urls = []
    soup = BeautifulSoup(html, "html.parser")
    img_tags = soup.find_all("img")
    for tag in img_tags:
        link = tag.get("src")
        if link:
            image_urls.append(urljoin(base_url, link))

    return image_urls


def extract_page_data(html: str, page_url: str) -> dict[str, str]:
    """Returns a dictionary with keys `url`, `heading`, `first_paragraph`, `outgoing_links`, `image_urls`."""
    page_data: PageData = {
        "url": page_url,
        "heading": get_heading_from_html(html),
        "first_paragraph": get_first_paragraph_from_html(html),
        "outgoing_links": get_urls_from_html(html, page_url),
        "image_urls": get_images_from_html(html, page_url),
    }
    return page_data


class AsyncCrawler:
    def __init__(self, base_url: str, max_concurrency: int, max_pages: int) -> None:
        self.base_url = base_url
        self.base_domain = urlsplit(base_url).netloc
        self.page_data: dict[str, PageData] = {}
        self.lock = asyncio.Lock()
        self.max_concurrency = max_concurrency
        self.max_pages = max_pages
        self.semaphore = asyncio.Semaphore(self.max_concurrency)
        self.session: aiohttp.ClientSession | None = None
        self.should_stop = False
        self.all_tasks: set[asyncio.Task[None]] = set()

    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: TracebackType | None,
    ) -> None:
        if self.session is not None:
            await self.session.close()

    async def add_page_visit(self, normalized_url: str) -> bool:
        async with self.lock:
            if self.should_stop:
                return False
            if normalized_url in self.page_data:
                return False
            if len(self.page_data) >= self.max_pages:
                self.should_stop = True
                print("Reached maximum number of pages to crawl.")
                for task in self.all_tasks:
                    if not task.done():
                        task.cancel()
                return False
            return True

    async def get_html(self, url: str) -> str | None:
        """Returns the `url`'s HTML. Raises errors if:
        - HTTP status code is error-level (400+)
        - Response content-type header is not `text/html`
        - Any other possible errors
        """
        if self.session is None:
            return None

        try:
            async with self.session.get(url) as resp:
                if resp.status > 399:
                    print(f"Error: HTTP {resp.status} for {url}")
                    return None

                content_type = resp.headers.get("Content-Type")
                if "text/html" not in content_type:
                    print(f"Error: Non-HTML content {content_type} for {url}")
                    return None

                return await resp.text()

        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None

    async def crawl_page(self, current_url: str) -> None:
        if self.should_stop:
            return

        current_url_obj = urlsplit(current_url)
        if current_url_obj.netloc != self.base_domain:
            return

        normalized_url = normalize_url(current_url)

        is_new = await self.add_page_visit(normalized_url)
        if not is_new:
            return

        async with self.semaphore:
            print(
                f"Crawling {current_url} (Active: {self.max_concurrency - self.semaphore._value})"
            )
            html = await self.get_html(current_url)
            if html is None:
                return

            page_info = extract_page_data(html, current_url)
            async with self.lock:
                self.page_data[normalized_url] = page_info

            next_urls = get_urls_from_html(html, self.base_url)

        if self.should_stop:
            return

        tasks: list[asyncio.Task[None]] = []
        for next_url in next_urls:
            task = asyncio.create_task(self.crawl_page(next_url))
            tasks.append(task)
            self.all_tasks.add(task)

        if tasks:
            try:
                await asyncio.gather(*tasks, return_exceptions=True)
            finally:
                for task in tasks:
                    self.all_tasks.discard(task)

    async def crawl(self) -> dict[str, PageData]:
        await self.crawl_page(self.base_url)
        return self.page_data


async def crawl_site_async(
    base_url: str, max_concurrency: int, max_pages: int
) -> dict[str, PageData]:
    async with AsyncCrawler(base_url, max_concurrency, max_pages) as crawler:
        return await crawler.crawl()
