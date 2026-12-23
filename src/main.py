import hashlib
import time
from datetime import datetime, timezone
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

def parse_book_detail(html: str, product_url: str, source_page: str) -> dict:
    """Extract raw fields from a single book detail page."""
    soup = BeautifulSoup(html, "html.parser")
    main = soup.select_one("div.product_main")
    if not main:
        raise ValueError(f"Missing product_main on {product_url}")

    title = main.select_one("h1").get_text(strip=True)
    price_text =main.select_one("p.price_color").get_text(strip=True)
    availability_text = " ".join(main.select_one("p.instock.availability").get_text().split())

    rating_el = main.select_one("p.star-rating")
    rating_classes = rating_el.get("class", []) if rating_el else []
    rating_text = ""
    for c in rating_classes:
        if c != "star-rating":
            rating_text = c
            break


    desc_header = soup.select_one("#product_description")
    desc_p = desc_header.find_next_sibling("p") if desc_header else None
    description = " ".join(desc_p.get_text().split()) if desc_p else None

    return {
        "title": title,
        "product_url": product_url,
        "price_text": price_text,
        "availability_text": availability_text,
        "rating_text": rating_text,
        "description": description,
        "source_page": source_page,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
if __name__ == "__main__":
    pairs = discover_book_urls(max_pages=3)
    first_url, first_source = pairs[0]
    book_html = fetch_page(first_url)
    print(parse_book_detail(book_html, first_url, first_source))