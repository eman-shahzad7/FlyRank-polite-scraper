import hashlib
import time
import urllib.robotparser
from pathlib import Path

import requests

BASE_URL = "https://books.toscrape.com"
USER_AGENT = "FlyRankLearningScraper/1.0 (student project; contact: emanshahzad985@gmail.com)"
DELAY_SECONDS = 2        # pause between real requests
MAX_RETRIES = 3
CACHE_DIR = Path("cache")

HEADERS = {"User-Agent": USER_AGENT}


def allowed_to_fetch(url: str) -> bool:
    rp = urllib.robotparser.RobotFileParser()
    response = requests.get(f"{BASE_URL}/robots.txt", headers=HEADERS, timeout=10)
    if response.status_code == 200:
        rp.parse(response.text.splitlines())
    else:
        rp.parse([])
    return rp.can_fetch(USER_AGENT, url)


def fetch_page(url: str) -> str:
    """Return the HTML of a page. Uses the cache if we already downloaded it."""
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
            time.sleep(DELAY_SECONDS)  # be slow and polite
            print(f"  GET {url} (attempt {attempt})")
            response = requests.get(url, headers=HEADERS, timeout=10)
            if response.status_code == 404:
                raise FileNotFoundError(f"404 not found: {url}")  # retrying won't help
            response.raise_for_status()
            response.encoding = "utf-8"  # stops "£" turning into "Â£"
            cache_file.write_text(response.text, encoding="utf-8")
            return response.text
        except FileNotFoundError:
            raise
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(2 ** attempt)  # wait longer after each failure
    raise RuntimeError(f"Failed after {MAX_RETRIES} attempts: {last_error}")


if __name__ == "__main__":
    html = fetch_page(f"{BASE_URL}/catalogue/page-1.html")
    print(f"Downloaded {len(html)} characters")