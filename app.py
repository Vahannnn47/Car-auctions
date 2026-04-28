from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import mysql.connector
import os
import threading

app = Flask(__name__)
CORS(app)

# ── DB ───────────────────────────────────────────────────────────────────────

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="00000000",
        database="carauctions"
    )


# ── API: list cars ────────────────────────────────────────────────────────────

@app.route("/api/cars")
def get_cars():
    page     = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page", 24))
    offset   = (page - 1) * per_page

    min_price = request.args.get("min_price")
    max_price = request.args.get("max_price")
    min_year  = request.args.get("min_year")
    max_year  = request.args.get("max_year")
    make      = request.args.get("make")
    search    = request.args.get("search", "").strip()

    filters = []
    params  = []

    if min_price: filters.append("price >= %s");               params.append(min_price)
    if max_price: filters.append("price <= %s");               params.append(max_price)
    if min_year:  filters.append("year >= %s");                params.append(min_year)
    if max_year:  filters.append("year <= %s");                params.append(max_year)
    if make:      filters.append("LOWER(make) = LOWER(%s)");   params.append(make)
    if search:    filters.append("title LIKE %s");             params.append(f"%{search}%")

    where = "WHERE " + " AND ".join(filters) if filters else ""

    conn = get_db()
    cur  = conn.cursor(dictionary=True)

    cur.execute(f"SELECT COUNT(*) as total FROM cars {where}", params)
    total = cur.fetchone()["total"]

    cur.execute(f"""
        SELECT id, title, year, make, model, price, location, image_url, source_url, scraped_at
        FROM cars {where}
        ORDER BY scraped_at DESC
        LIMIT %s OFFSET %s
    """, params + [per_page, offset])

    cars = cur.fetchall()

    # Convert Decimal / datetime to JSON-safe types
    for c in cars:
        if c.get("price") is not None:
            c["price"] = float(c["price"])
        if c.get("scraped_at") is not None:
            c["scraped_at"] = str(c["scraped_at"])

    cur.close()
    conn.close()

    return jsonify({
        "cars":     list(cars),
        "total":    total,
        "page":     page,
        "per_page": per_page,
        "pages":    (total + per_page - 1) // per_page
    })


# ── API: single car ───────────────────────────────────────────────────────────

@app.route("/api/cars/<int:car_id>")
def get_car(car_id):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM cars WHERE id = %s", (car_id,))
    car = cur.fetchone()
    cur.close()
    conn.close()

    if not car:
        return jsonify({"error": "Not found"}), 404

    if car.get("price") is not None:
        car["price"] = float(car["price"])
    if car.get("scraped_at") is not None:
        car["scraped_at"] = str(car["scraped_at"])

    return jsonify(car)


# ── API: distinct makes for filter dropdown ───────────────────────────────────

@app.route("/api/makes")
def get_makes():
    conn = get_db()
    cur  = conn.cursor()
    cur.execute("SELECT DISTINCT make FROM cars WHERE make IS NOT NULL ORDER BY make")
    makes = [row[0] for row in cur.fetchall()]
    cur.close()
    conn.close()
    return jsonify(makes)


# ── API: stats ────────────────────────────────────────────────────────────────

@app.route("/api/stats")
def get_stats():
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute("""
        SELECT
            COUNT(*)                                        AS total,
            MIN(price)                                      AS min_price,
            MAX(price)                                      AS max_price,
            AVG(price)                                      AS avg_price,
            MIN(year)                                       AS min_year,
            MAX(year)                                       AS max_year,
            COUNT(DISTINCT make)                            AS makes_count,
            MAX(scraped_at)                                 AS last_scraped
        FROM cars
    """)
    row = cur.fetchone()
    cur.close()
    conn.close()

    for k in ("min_price", "max_price", "avg_price"):
        if row.get(k) is not None:
            row[k] = float(row[k])
    if row.get("last_scraped"):
        row["last_scraped"] = str(row["last_scraped"])

    return jsonify(row)


# ── API: scrape (runs in background thread) ───────────────────────────────────

_scrape_status = {"running": False, "message": "Idle"}

@app.route("/api/scrape", methods=["POST"])
def trigger_scrape():
    global _scrape_status
    if _scrape_status["running"]:
        return jsonify({"status": "already_running", "message": _scrape_status["message"]})

    pages = int(request.json.get("pages", 10)) if request.is_json else 10

    def _run():
        global _scrape_status
        _scrape_status = {"running": True, "message": "Scraping Copart..."}
        try:
            from scraper_copart import scrape_copart, save_cars
            cars = scrape_copart(pages=pages, headless=False)
            saved = save_cars(cars)
            _scrape_status = {"running": False, "message": f"Done! Scraped {len(cars)}, saved {saved} cars."}
        except Exception as e:
            _scrape_status = {"running": False, "message": f"Error: {e}"}

    threading.Thread(target=_run, daemon=True).start()
    return jsonify({"status": "started", "message": "Scraping started in background."})


@app.route("/api/scrape/status")
def scrape_status():
    return jsonify(_scrape_status)


# ── Pages ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/car/<int:car_id>")
def car_detail(car_id):
    return render_template("detail.html", car_id=car_id)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)