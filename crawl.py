from urllib.parse import urlsplit
from bs4 import BeautifulSoup, Tag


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
