import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="00000000"
)
cur = conn.cursor()

# Create database
cur.execute("CREATE DATABASE IF NOT EXISTS carauctions;")
cur.close()
conn.close()

print("Done: Database created!")

# Now create the table
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="00000000",
    database="carauctions"
)
cur = conn.cursor()

cur.execute("""
    CREATE TABLE IF NOT EXISTS cars (
        id          INT AUTO_INCREMENT PRIMARY KEY,
        title       VARCHAR(255),
        year        INT,
        make        VARCHAR(100),
        model       VARCHAR(100),
        price       DECIMAL(10, 2),
        location    VARCHAR(255),
        image_url   TEXT,
        source_url  VARCHAR(500) UNIQUE,
        scraped_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
""")

# Note: MySQL doesn't support IF NOT EXISTS for CREATE INDEX directly in all versions, 
# but for simplicity in this setup script we can just try/except or just split them.
# mysql-connector might throw an error if the index exists.
try:
    cur.execute("CREATE INDEX idx_cars_year   ON cars(year);")
except:
    pass
try:
    cur.execute("CREATE INDEX idx_cars_price  ON cars(price);")
except:
    pass
try:
    cur.execute("CREATE INDEX idx_cars_make   ON cars(make);")
except:
    pass

conn.commit()
cur.close()
conn.close()

print("Done: Tables created!")