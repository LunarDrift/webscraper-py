from urllib.parse import urlsplit


def normalize_url(url: str) -> str:
    split_result = urlsplit(url)
    full_path = f"{split_result.netloc}{split_result.path}"
    return full_path.rstrip("/").lower()
