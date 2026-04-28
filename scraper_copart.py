"""
Copart scraper - browser-based with smart title extraction.
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
import mysql.connector
import time
import re

COPART_EMAIL    = "vahanjaghcpanyan@gmail.com"
COPART_PASSWORD = "@Car777_"


# ── DB ───────────────────────────────────────────────────────────────────────

def get_db():
    return mysql.connector.connect(
        host="localhost", user="root",
        password="00000000", database="carauctions"
    )


# ── DRIVER ───────────────────────────────────────────────────────────────────

def build_driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=options
    )
    driver.execute_cdp_cmd(
        "Page.addScriptToEvaluateOnNewDocument",
        {"source": "Object.defineProperty(navigator,'webdriver',{get:()=>undefined})"}
    )
    return driver


# ── LOGIN ────────────────────────────────────────────────────────────────────

def login(driver):
    driver.get("https://www.copart.com/login/")
    print("Loading Copart login page...")
    time.sleep(5)

    # Try auto-fill using React-compatible native setter
    try:
        has_pwd = driver.execute_script(
            "return !!document.querySelector(\"input[type='password']\")"
        )
        if has_pwd:
            driver.execute_script("""
                var setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
                var all = Array.from(document.querySelectorAll("input"));
                var em = all.find(i => i.type==='email'|| i.name==='username'|| i.name==='email'
                    ||(i.placeholder||'').toLowerCase().includes('email')
                    ||(i.placeholder||'').toLowerCase().includes('username'));
                var pw = all.find(i => i.type==='password');
                if(em){ setter.call(em, arguments[0]); em.dispatchEvent(new Event('input',{bubbles:true})); em.dispatchEvent(new Event('change',{bubbles:true})); }
                if(pw){ setter.call(pw, arguments[1]); pw.dispatchEvent(new Event('input',{bubbles:true})); pw.dispatchEvent(new Event('change',{bubbles:true})); }
            """, COPART_EMAIL, COPART_PASSWORD)
            time.sleep(1)

            driver.execute_script("""
                var btns = Array.from(document.querySelectorAll("button,input[type='submit']"));
                var b = btns.find(b => {
                    var t=(b.textContent||b.value||'').toLowerCase();
                    return b.type==='submit'||t.includes('sign in')||t.includes('log in')||t.includes('login');
                });
                if(b) b.click();
            """)
            time.sleep(8)
    except Exception as e:
        print(f"Auto-fill error: {e}")

    # Wait for manual login if needed
    if "login" in driver.current_url.lower():
        print("\n" + "="*60)
        print("AUTO-LOGIN FAILED — Chrome window is open.")
        print(f"Please log in manually: {COPART_EMAIL}")
        print("Waiting up to 90 seconds...")
        print("="*60)
        deadline = time.time() + 90
        while time.time() < deadline:
            if "login" not in driver.current_url.lower():
                print("Logged in!")
                break
            time.sleep(2)
        else:
            print("Login timeout. Continuing anyway.")

    print(f"Post-login URL: {driver.current_url}")
    time.sleep(3)


# ── TITLE FROM URL SLUG ───────────────────────────────────────────────────────

def title_from_slug(url):
    """
    Extract a clean title from Copart lot URL slug.
    e.g. /lot/12345/clean-title-2024-hyundai-elantra-sel-... → 2024 Hyundai Elantra Sel
    """
    if not url:
        return None
    # Remove lot number and leading /
    slug = re.sub(r".*/lot/\d+/", "", url).split("?")[0].strip("/")
    # Remove prefixes like 'clean-title-', 'salvage-', 'non-repairable-', etc.
    slug = re.sub(r"^(clean-title-|salvage-|non-repairable-|cert-of-dest-|parts-only-)", "", slug)
    # Remove trailing location (state codes, city names after last year)
    # Format: 2024-hyundai-elantra-sel-nl-st-john-s  →  stop before 2-letter state
    parts = slug.split("-")
    # Find where the location suffix starts (2-letter state code after year+make+model)
    clean = []
    for i, p in enumerate(parts):
        if i >= 4 and len(p) <= 2 and p.isalpha():
            break
        clean.append(p)
    title = " ".join(clean).title()
    return title if len(title) > 4 else None


# ── SCRAPE ONE PAGE ───────────────────────────────────────────────────────────

def scrape_page(driver, page_num):
    """Navigate to a Copart search page and extract all lot data."""
    url = (f"https://www.copart.com/lotSearchResults/?free=true"
           f"&query=&page={page_num}&size=100")
    driver.get(url)
    time.sleep(6)

    # Wait for table rows
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "tbody tr, .lot-details"))
        )
    except Exception:
        pass

    # Use JS to extract ALL lot data cleanly from the page
    lots = driver.execute_script("""
        var results = [];
        // Try table rows (Copart uses a data table)
        var rows = document.querySelectorAll("tbody tr");
        rows.forEach(function(row) {
            var cells = row.querySelectorAll("td");
            if (cells.length < 3) return;

            // Find the lot link
            var link = row.querySelector("a[href*='/lot/']");
            var sourceUrl = link ? link.href : null;

            // Find the image
            var img = row.querySelector("img");
            var imageUrl = img ? (img.src || img.getAttribute('data-src') || '') : '';
            // Upgrade to full-size
            imageUrl = imageUrl.replace(/_th[bn]\\./g, '_ful.');

            // Bid/price — look for $ amounts
            var price = null;
            cells.forEach(function(td) {
                var t = td.innerText || '';
                var m = t.match(/\\$([\\d,\\.]+)/);
                if (m && price === null) {
                    var v = parseFloat(m[1].replace(/,/g, ''));
                    if (v > 100) price = v;  // ignore tiny values
                }
            });

            if (sourceUrl) {
                results.push({
                    source_url: sourceUrl,
                    image_url:  imageUrl || null,
                    price:      price
                });
            }
        });
        return results;
    """)

    return lots or []


# ── PARSE LOT DATA ────────────────────────────────────────────────────────────

def parse_price(text):
    if not text: return None
    text = re.sub(r"[^\d.]", "", str(text))
    try: return float(text)
    except: return None


def parse_lot(lot):
    source_url = lot.get("source_url") or ""
    image_url  = lot.get("image_url")
    price      = lot.get("price")

    # Extract title from URL slug
    title = title_from_slug(source_url)
    if not title:
        return None

    # Parse year/make/model from title
    parts = title.split(" ", 2)
    year  = None
    make  = None
    model = None
    if parts and re.fullmatch(r"\d{4}", parts[0]):
        try:
            year = int(parts[0])
        except Exception:
            pass
        make  = parts[1] if len(parts) > 1 else None
        model = parts[2] if len(parts) > 2 else None

    # Extract location from URL (last segment after state code)
    location = "Unknown"
    m = re.search(r"/lot/\d+/[^/]+-([a-z]{2})-(.+)$", source_url)
    if m:
        state = m.group(1).upper()
        city  = m.group(2).replace("-", " ").replace("'", "").title()
        location = f"{city}, {state}"

    if image_url and not image_url.startswith("http"):
        image_url = None

    return (title, year, make, model, price, location, image_url, source_url)


# ── MAIN SCRAPER ──────────────────────────────────────────────────────────────

def scrape_copart(pages=10):
    driver = build_driver()
    login(driver)

    all_cars = []

    for page in range(1, pages + 1):
        print(f"Scraping page {page}...", end=" ", flush=True)
        lots = scrape_page(driver, page)
        print(f"{len(lots)} lots found.")

        if not lots:
            print("No lots on this page — stopping.")
            break

        for lot in lots:
            parsed = parse_lot(lot)
            if parsed:
                all_cars.append(parsed)
                print(f"  + {parsed[0]}")

        time.sleep(2)

    driver.quit()
    print(f"\nTotal scraped: {len(all_cars)} cars.")
    return all_cars


# ── SAVE ─────────────────────────────────────────────────────────────────────

def save_cars(cars):
    if not cars:
        print("No cars to save.")
        return 0
    conn = get_db()
    cur  = conn.cursor()
    saved = 0
    for car in cars:
        try:
            cur.execute("""
                INSERT INTO cars (title, year, make, model, price, location, image_url, source_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    price=VALUES(price),
                    image_url=VALUES(image_url),
                    location=VALUES(location)
            """, car)
            saved += 1
        except Exception as e:
            pass
    conn.commit()
    cur.close()
    conn.close()
    print(f"Saved/updated {saved} cars.")
    return saved


if __name__ == "__main__":
    # Clear old bad data first
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("DELETE FROM cars WHERE title LIKE '%Odometer%' OR title LIKE '%Estimated%'")
    conn.commit()
    print(f"Cleared {cur.rowcount} bad records.")
    cur.close()
    conn.close()

    cars = scrape_copart(pages=10)
    save_cars(cars)