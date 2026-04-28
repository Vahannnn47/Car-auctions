import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="00000000",
    database="carauctions"
)
cur = conn.cursor()

# Delete all test/fake cars
cur.execute("DELETE FROM cars WHERE source_url LIKE 'http://example.com/%'")
conn.commit()
print(f"Deleted {cur.rowcount} test cars from database.")

# Show remaining count
cur.execute("SELECT COUNT(*) FROM cars")
total = cur.fetchone()[0]
print(f"Remaining cars in DB: {total}")

cur.close()
conn.close()
