import requests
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


def get_html(url: str) -> str:
    """Returns the `url`'s HTML. Raises errors if:
    - HTTP status code is error-level (400+)
    - Response content-type header is not `text/html`
    - Any other possible errors
    """
    try:
        resp = requests.get(url, headers={"User-Agent": "BootCrawler/1.0"})
    except Exception as e:
        raise Exception(f"network error while fetching {url}: {e}")

    if resp.status_code > 399:
        raise Exception(f"bad Status Code: {resp.status_code} {resp.reason}")

    if "text/html" not in resp.headers.get("Content-Type"):
        raise Exception(f"got non-HTML response: {resp.headers.get('Content-Type')}")

    return resp.text


def safe_get_html(url: str) -> str | None:
    try:
        return get_html(url)
    except Exception as e:
        print(f"{e}")
        return None


def crawl_page(
    base_url: str, current_url: str | None = None, page_data: dict[str, PageData] = None
) -> dict[str, PageData]:
    """Uses recursion to traverse a website.
    - `base_url`: the root URL of the website to crawl.
    - `current_url`: the current URL being crawled.
    - `page_data`: dictionary that stores all the rich data extracted from each page, keyed by normalized URL."""

    if current_url is None:
        current_url = base_url
    if page_data is None:
        page_data = {}

    base_url_obj = urlsplit(current_url)
    current_url_obj = urlsplit(current_url)
    if current_url_obj.netloc != base_url_obj.netloc:
        return page_data

    normalized_url = normalize_url(current_url)
    if normalized_url in page_data:
        return page_data

    print(f"crawling {current_url}")
    html = safe_get_html(current_url)
    if html is None:
        return page_data

    page_info = extract_page_data(html, current_url)
    page_data[normalized_url] = page_info

    next_urls = get_urls_from_html(html, current_url)
    for next_url in next_urls:
        page_data = crawl_page(base_url, next_url, page_data)

    return page_data
