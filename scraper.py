import requests
from bs4 import BeautifulSoup
import mysql.connector
import time

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="00000000",
        database="carauctions"
    )

def scrape_cars():
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    url = "https://www.cars.com/shopping/results/?page_size=20&list_price_max=&makes[]=&maximum_distance=all&models[]=&stock_type=used&zip="

    response = requests.get(url, headers=headers, timeout=10)
    soup = BeautifulSoup(response.text, "html.parser")

    cars = []
    for card in soup.select("vehicle-card"):
        try:
            title = card.select_one(".title").get_text(strip=True)
            price_el = card.select_one(".primary-price")
            price = float(price_el.get_text(strip=True).replace("$","").replace(",","")) if price_el else None
            location = card.select_one(".miles-from").get_text(strip=True) if card.select_one(".miles-from") else "Unknown"
            img = card.select_one("img")
            image_url = img["src"] if img else None
            link = card.select_one("a")
            source_url = "https://www.cars.com" + link["href"] if link else None

            parts = title.split(" ", 2)
            year  = int(parts[0]) if parts[0].isdigit() else None
            make  = parts[1] if len(parts) > 1 else None
            model = parts[2] if len(parts) > 2 else None

            cars.append((title, year, make, model, price, location, image_url, source_url))
            print(f"Found: {title}")
        except Exception as e:
            print(f"Skipping: {e}")
            continue

    return cars

def save_cars(cars):
    conn = get_db()
    cur = conn.cursor()
    saved = 0
    for car in cars:
        try:
            cur.execute("""
                INSERT INTO cars (title, year, make, model, price, location, image_url, source_url)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, car)
            saved += 1
        except Exception as e:
            print(f"Skipping duplicate: {e}")
    conn.commit()
    cur.close()
    conn.close()
    print(f"✓ Saved {saved} cars!")

if __name__ == "__main__":
    print("Scraping cars...")
    cars = scrape_cars()
    save_cars(cars)