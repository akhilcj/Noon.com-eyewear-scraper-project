import sqlite3
import random
import time
import playwright
from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

# Database setup and operations
def connect_db():
    print("Connecting to the database...")
    return sqlite3.connect("noon_eyeglasses.db")

def alter_product_links_table():
    print(
        "Checking if 'status' column exists in product_links table..."
        )
    conn = connect_db()
    cursor = conn.cursor()

    # Check if the 'status' column exists
    cursor.execute("PRAGMA table_info(product_links)")
    columns = cursor.fetchall()

    # Check if the 'status' column is present in the table
    if any(col[1] == 'status' for col in columns):
        print(
            "Column 'status' already exists. No changes made."
            )
    else:
        # If the column doesn't exist, add it
        print(
            "Altering product_links table to add 'status' column..."
            )
        cursor.execute(
            "ALTER TABLE product_links ADD COLUMN status INTEGER DEFAULT 0"
            )
        conn.commit()
        print("Column 'status' added successfully.")

    conn.close()

def create_noon_product_data_table():
    print("Creating 'noon_product_data' table...")
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS noon_product_data (
        url TEXT,
        page_title TEXT,
        model_number TEXT,
        rating TEXT,
        review_count TEXT,
        sold_by TEXT,
        seller_rating TEXT,
        positive_review_percentage TEXT,
        specifications TEXT,
        sale_price TEXT,
        discount_price TEXT,
        savings TEXT
    )""")
    conn.commit()
    conn.close()

def create_failed_urls_table():
    print("Creating 'failed_urls' table...")
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS failed_urls (
        failed_url TEXT,
        reason TEXT
    )""")
    conn.commit()
    conn.close()

def get_urls_to_scrape():
    print("Fetching URLs to scrape with status 0...")
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT product_link FROM product_links WHERE status = 0"
        )
    urls = cursor.fetchall()
    conn.close()
    print(f"Found {len(urls)} URLs to scrape.")
    return [url[0] for url in urls]

def update_url_status(url, status):
    print(f"Updating status of URL {url} to {status}...")
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE product_links SET status = ? WHERE product_link = ?", 
        (status, url)
        )
    conn.commit()
    conn.close()

def save_failed_url(url, reason):
    print(f"Saving failed URL {url} with reason: {reason}...")
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO failed_urls (failed_url, reason) VALUES (?, ?)",
        (url, reason)
          )
    conn.commit()
    conn.close()

# Browser setup and scraping functions
def setup_browser():
    print("Setting up the browser...")
    playwright = sync_playwright().start()
    browser = playwright.chromium.launch(headless=False)  # Set to True for headless mode
    page = browser.new_page()
    return playwright, browser, page

def set_headers(page, url):
    print("Setting headers for the page request...")
    with open("data/user_agents.txt", "r") as f:
        user_agents = f.readlines()
    user_agent = random.choice(user_agents).strip()
    print(f"Using user-agent: {user_agent}")

    headers = {
        "user-agent": user_agent,
        "referer": url,
        "accept": "application/json, text/plain, */*"
    }
    page.set_extra_http_headers(headers)

def visit_page(page, url):
    print(f"Visiting URL: {url}")
    time.sleep(random.uniform(3, 5))
    page.goto(url, timeout=200000)
    print(f"Page {url} loaded successfully.")

def extract_title(page):
    title = page.title()
    print(f"Extracted page title: {title}")
    return title

def get_model_number(soup):
    model_number = soup.find(
        "div", 
        class_="modelNumber"
    )
    
    if model_number:
        model_text = model_number.text.strip()
        model_num = model_text.split(" : ")[-1]
    else:
        model_num = "Model number not found."
    
    print(f"Extracted model number: {model_num}")
    
    return model_num

def get_review_and_rating(soup):
    rating = soup.find(
        "div", 
        class_="sc-9cb63f72-2 dGLdNc"
    )
    
    reviews = soup.find(
        "span", 
        class_="sc-9cb63f72-5 DkxLK"
    )
    
    if rating:
        rating_value = rating.text.strip()
    else:
        rating_value = "Rating not found."
    
    if reviews:
        review_count = reviews.text.strip()
    else:
        review_count = "Review count not found."
    
    print(
        f"Extracted rating: {rating_value}, "
        f"Review count: {review_count}"
    )
    
    return rating_value, review_count

def get_sold_by(soup):
    sold_by = soup.find(
        "span", 
        class_="allOffers"
    )
    
    if sold_by:
        sold_by_text = sold_by.text.strip()
    else:
        sold_by_text = "Seller information not found."
    
    print(f"Extracted sold by: {sold_by_text}")
    
    return sold_by_text

def scrape_seller_details(soup):
    seller_rating_tag = soup.select_one(
        "div.sc-fb51bf29-0 span.sc-fb51bf29-1"
    )
    
    if seller_rating_tag:
        seller_rating = seller_rating_tag.text.strip()
    else:
        seller_rating = "N/A"
    
    positive_rating_tag = soup.select_one(
        "div.sc-cf1d50e0-4 span"
    )
    
    if positive_rating_tag:
        positive_rating = positive_rating_tag.text.strip()
    else:
        positive_rating = "N/A"
    
    print(
        f"Extracted seller rating: {seller_rating}, "
        f"Positive review percentage: {positive_rating}"
    )
    
    return seller_rating, positive_rating

def scrape_specifications(soup):
    specs = {}
    table = soup.find("table")
    
    if table:
        rows = table.find_all("tr")
        
        for row in rows:
            cols = row.find_all("td")
            
            if len(cols) == 2:
                key = cols[0].text.strip()
                value = cols[1].text.strip()
                specs[key] = value
    
    print(
        f"Extracted specifications: {specs}"
    )
    
    return specs

def scrape_price_details(soup):
    sale_price_tag = soup.find(
        "div", 
        class_="priceNow"
    )
    
    discount_price_tag = soup.find(
        "div", 
        class_="priceWas"
    )
    
    saving_tag = soup.find(
        "div", 
        class_="priceSaving"
    )
    
    if sale_price_tag:
        sale_price = sale_price_tag.text.strip()
    else:
        sale_price = "Sale price not found."
    
    if discount_price_tag:
        discount_price = discount_price_tag.text.strip()
    else:
        discount_price = "Discount price not found."
    
    if saving_tag:
        saving = saving_tag.text.strip()
    else:
        saving = "Saving details not found."
    
    print(
        f"Extracted prices:\n"
        f"  Sale price: {sale_price}\n"
        f"  Discount price: {discount_price}\n"
        f"  Savings: {saving}"
    )
    
    return sale_price, discount_price, saving

def close_browser(playwright, browser):
     print("Closing the browser...")
     browser.close()
     playwright.stop()

def scrape_product_data(url):
    try:
        print(
            f"Starting to scrape product data for URL: {url}"
        )
        
        playwright, browser, page = setup_browser()
        set_headers(page, url)
        visit_page(page, url)
        
        title = extract_title(page)

        # Get the page content and parse it using BeautifulSoup
        html_content = page.content()
        soup = BeautifulSoup(
            html_content, 
            "html.parser"
        )

        model_number = get_model_number(soup)
        rating, reviews = get_review_and_rating(soup)
        seller = get_sold_by(soup)
        seller_rating, positive_rating = scrape_seller_details(soup)
        specifications = scrape_specifications(soup)
        sale_price, discount_price, savings = scrape_price_details(soup)

        # Save the data to noon_product_data table
        conn = connect_db()
        cursor = conn.cursor()

        cursor.execute(
            """
            INSERT INTO noon_product_data (
                url, 
                page_title, 
                model_number, 
                rating, 
                review_count, 
                sold_by, 
                seller_rating, 
                positive_review_percentage, 
                specifications, 
                sale_price, 
                discount_price, 
                savings
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, 
            (
                url, title, model_number, rating, 
                reviews, seller, seller_rating, 
                positive_rating, str(specifications), 
                sale_price, discount_price, savings
            )
        )

        conn.commit()
        conn.close()

        # Update the status of the URL in product_links
        update_url_status(url, 1)

        close_browser(playwright, browser)
    
    except Exception as e:
        print(
            f"Error processing {url}: {e}"
        )
        
        save_failed_url(url, str(e))
        close_browser(playwright, browser)

def scrape_all_urls():
    print("Starting the scraping process for all URLs...")
    urls = get_urls_to_scrape()
    for url in urls:
        scrape_product_data(url)

if __name__ == "__main__":
    alter_product_links_table()
    create_noon_product_data_table()
    create_failed_urls_table()
    
    scrape_all_urls()