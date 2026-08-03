# Web Scraper in Python
A CLI application that generates a report of internal links for any website by crawling each page of the site. Saves the results into a JSON file within the project directory.

## Requirements
- Python 3.10+
- [uv](https://docs.astral.sh/uv/)

## Setup
Clone the repo and sync dependencies:
```bash
git clone https://github.com/LunarDrift/webscraper-py
cd webscraper-py
uv sync
```

`uv sync` will automatically create a virtual environment and install the dependencies into it.

## Usage
```bash
uv run main.py <URL> <MAX_CONCURRENCY> <MAX_PAGES>
```

Example:
```bash
uv run main.py "https://learnwebscraping.dev/practice/ecommerce/" 2 20
```

### Arguments
- `URL`: The starting URL to crawl
- `MAX_CONCURRENCY`: The maximum number of concurrent requests
- `MAX_PAGES`: The maximum number of pages to crawl before stopping
