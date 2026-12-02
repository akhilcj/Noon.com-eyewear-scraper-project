# Noon Eyewear Scraper

A two-stage Python web scraper that collects product URLs and product page details from a JavaScript-rendered e-commerce site (noon.com, UAE eyewear category). Built with Playwright, BeautifulSoup and SQLite.

## How it works

**Stage 1: `src/collect_links.py`**
- Reads category URLs from `data/category_urls.txt`.
- Opens each category page with Playwright and scrolls to trigger lazy-loaded products.
- Extracts product links with BeautifulSoup and strips query strings.
- Follows pagination, stopping when a page returns no new links.
- Stores links in SQLite with a unique constraint to prevent duplicates.
- Waits a random 5–7 seconds between pages.

**Stage 2: `src/scrape_products.py`**
- Reads every link with `status = 0` from the database.
- Visits each product page and extracts the title, specifications, and the fields listed under Known issues.
- Saves records to the `noon_product_data` table and sets the link's `status` to 1, so an interrupted run can resume.
- Records failures, with the error message, in a `failed_urls` table.

## Database tables

| Table | Purpose |
|---|---|
| `product_links` | Collected URLs and their status (0 = pending, 1 = done) |
| `noon_product_data` | Extracted product details |
| `failed_urls` | URLs that failed, with the reason |

## Results from one run

| Metric | Value |
|---|---|
| Unique product URLs collected | 801 |
| Product pages processed | 800 |
| Failed pages | 1 (navigation timeout, logged) |
| Pages with specifications extracted | 588 of 800 |

## Known issues

- **Price, rating, review count, seller and model number are currently not extracted.** The selectors return empty values, and I am debugging them. Likely causes are content that has not finished loading when the page is read, and auto-generated CSS class names that change.
- Pages are marked as done even when most fields are empty. Planned fix: validate each record and send incomplete ones to `failed_urls`.
- One browser is launched per product page, which is slow. Planned fix: reuse a single browser session.

## Setup

```bash
pip install playwright beautifulsoup4
playwright install chromium
```

Create `data/category_urls.txt` with one category URL per line, each already containing a query string (the script appends `&page=N`). Then run:

```bash
python src/collect_links.py
python src/scrape_products.py
```

`scrape_products.py` also reads `data/user_agents.txt`, which is not included in this repository. Add your own file with one user agent per line, or edit the script to use a single one.

## Responsible use

This project is for learning. Before running it, check the site's terms of service and robots.txt, keep the delays between requests, and don't republish scraped data. The database files are excluded from this repository for that reason.

## Tech stack

Python, Playwright, BeautifulSoup, SQLite
