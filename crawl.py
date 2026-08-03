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
