

import asyncio
import sqlite3
import random
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup


# Database setup
db_filename = "noon_eyeglasses.db"

def init_db():
    conn = sqlite3.connect(db_filename)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS product_links (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_link TEXT UNIQUE,
            status INTEGER DEFAULT 0
        )
    """)

    cursor.execute("PRAGMA table_info(product_links)")
    columns = {column[1] for column in cursor.fetchall()}
    if "status" not in columns:
        cursor.execute(
            "ALTER TABLE product_links "
            "ADD COLUMN status INTEGER DEFAULT 0"
        )

    conn.commit()
    conn.close()

def get_category_urls():
    with open("data/category_urls.txt", "r") as f:
        return [
            line.strip() for line in f 
            if line.strip()
        ]
    
def save_links_to_db(cursor, links):
    try:
        cursor.executemany(
            "INSERT INTO product_links (product_link) VALUES (?)",
              links)
    except sqlite3.IntegrityError:
        print("Skipping duplicate entry...")

def extract_product_links(soup):
    links = []

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]
        if "/p/" not in href:
            continue

        if href.startswith("http"):
            link = href
        else:
            link = "https://www.noon.com" + href

        link = link.split("?", 1)[0]
        if link not in links:
            links.append(link)

    return links

async def scrape_category(page, cursor, base_url):
    page_number = 1
    
    while True:
        url = f"{base_url}&page={page_number}"
        print(f"\nVisiting Page {page_number}: {url}")
        
        await page.goto(
            url, 
            wait_until="load", 
            timeout=200000
        )
        
        await page.wait_for_load_state(
            "domcontentloaded"
        )

        # Scroll down to load all products
        for _ in range(10):
            await page.evaluate(
                "window.scrollTo(0, document.body.scrollHeight)"
            )
            await asyncio.sleep(2)

        content = await page.content()
        
        soup = BeautifulSoup(
            content,
            "html.parser"
        )
        
        new_links = [
            (link,) for link in extract_product_links(soup) 
            if not cursor.execute(
                "SELECT COUNT(*) FROM product_links WHERE product_link=?", 
                (link,)
            ).fetchone()[0]
        ]
        
        if new_links:
            save_links_to_db(cursor, new_links)
            cursor.connection.commit()
            
            print(
                f"Scraped {len(new_links)} new URLs "
                f"from Page {page_number}"
            )
        else:
            print(
                f"No new URLs found on Page {page_number}, "
                "moving to next category..."
            )
            break  # Stop if no new URLs are found

        page_number += 1
        
        await asyncio.sleep(
            random.uniform(5, 7)  # Randomized delay (5 to 7 seconds)
        )

async def fetch_product_links():
    category_urls = get_category_urls()
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        await page.set_extra_http_headers({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        })

        conn = sqlite3.connect(db_filename)
        cursor = conn.cursor()
        
        for base_url in category_urls:
            print(f"\nScraping category: {base_url}")
            await scrape_category(page, cursor, base_url)
        
        conn.close()
        await browser.close()
        print("\nFinal scraping completed! All links saved to the database.")

# Initialize database
init_db()

# Run the async function
asyncio.run(fetch_product_links())


