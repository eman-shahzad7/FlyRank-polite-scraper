import hashlib
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com"
USER_AGENT = "FlyRankLearningScraper/1.0 (student project; contact: emanshahzad985@gamil.com)"
DELAY_SECONDS = 2
MAX_RETRIES = 3
CACHE_DIR = Path("cache")

HEADERS = {"User-Agent": USER_AGENT}
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


def allowed_to_fetch(url: str) -> bool:
    rp = urllib.robotparser.RobotFileParser()
    response = requests.get(f"{BASE_URL}/robots.txt", headers=HEADERS, timeout=10)
    if response.status_code == 200:
        rp.parse(response.text.splitlines())
    else:
        rp.parse([])
    return rp.can_fetch(USER_AGENT, url)


def fetch_page(url: str) -> str:
    CACHE_DIR.mkdir(exist_ok=True)
    cache_file = CACHE_DIR / (hashlib.md5(url.encode()).hexdigest() + ".html")
    if cache_file.exists():
        print(f"  (cache) {url}")
        return cache_file.read_text(encoding="utf-8")

    if not allowed_to_fetch(url):
        raise PermissionError(f"robots.txt does not allow fetching {url}")

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            time.sleep(DELAY_SECONDS)
            print(f"  GET {url} (attempt {attempt})")
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 404:
                raise FileNotFoundError(f"404 not found: {url}")
            response.raise_for_status()
            response.encoding = "utf-8"
            cache_file.write_text(response.text, encoding="utf-8")
            return response.text
        except FileNotFoundError:
            raise
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {last_error}")

def discover_book_urls(max_pages: int=3) -> list[tuple[str, str]]:
    """Follow 'next' links up to max_pages and return (book_url, source_page) pairs."""
    current_url = f"{BASE_URL}/catalogue/page-1.html"
    pages_visited = 0
    discovered: list[tuple[str, str]] = []

    while current_url and pages_visited < max_pages:
        html = fetch_page(current_url)
        soup = BeautifulSoup(html, "html.parser")
        pages_visited += 1

        for article in soup.select("article.product_pod h3 a"):
            href = article.get("href", "")
            absolute_url = urljoin(current_url, href)
            discovered.append((absolute_url, current_url))
            
        next_link = soup.select_one("li.next a")
        current_url = urljoin(current_url, next_link["href"]) if next_link else None

    seen = set()
    unique_pairs: list[tuple[str, str]] = []
    for book_url, source_page in discovered:
        if book_url not in seen:
            seen.add(book_url)
            unique_pairs.append((book_url, source_page))

    print(f"catalogue_pages={pages_visited}, discovered={len(discovered)}, unique_urls={len(unique_pairs)}")
    return unique_pairs


if __name__ == "__main__":
    discover_book_urls(max_pages=3)