# The Polite Scraper

A polite, cached scraping pipeline built with python, Requests, BeautifulSoup, and Pydantic.

## Target classification

* **Target site:** `https://toscrape.com` (Books to Scrape)
* **why it is appropriate:** Books to Scrape is a public sandbox website created specifically for developers to practice web scraping safely without affecting a live commercial store.
* **Scopr:** Only the first 3 catalogue pages and their 60 book detail pages.
* **Data collected:** Book Title, absolute product URL, raw `price_text`, numeric `price_gbp`, `availability_text`, `rating_text`, `description`, `source_page`, and `fetched_at`` timestamp.
* **robots.txt check:** Requesting `https://toscrape.com` returns `404 Not Found` (no `robots.txt` file found).
* **Safety commitment:** I will not reuse this code on another site without checking its rule and terms first.


# How to run

1. Install dependencies:
   ```bash
   pip install -r requirements.txt