import mysql.connector

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="00000000",
    database="carauctions"
)
cur = conn.cursor()

test_cars = [
    ("2020 Toyota Camry", 2020, "Toyota", "Camry", 18500.00, "Los Angeles, CA", "https://via.placeholder.com/300x200?text=2020+Camry", "http://example.com/1"),
    ("2019 Honda Civic", 2019, "Honda", "Civic", 16200.00, "New York, NY", "https://via.placeholder.com/300x200?text=2019+Civic", "http://example.com/2"),
    ("2021 Ford F-150", 2021, "Ford", "F-150", 32000.00, "Dallas, TX", "https://via.placeholder.com/300x200?text=2021+F-150", "http://example.com/3"),
    ("2018 Chevrolet Malibu", 2018, "Chevrolet", "Malibu", 14500.00, "Chicago, IL", "https://via.placeholder.com/300x200?text=2018+Malibu", "http://example.com/4"),
    ("2022 Tesla Model 3", 2022, "Tesla", "Model 3", 45000.00, "San Francisco, CA", "https://via.placeholder.com/300x200?text=2022+Model+3", "http://example.com/5"),
    ("2020 BMW 3 Series", 2020, "BMW", "3 Series", 42000.00, "Boston, MA", "https://via.placeholder.com/300x200?text=2020+BMW", "http://example.com/6"),
    ("2019 Audi A4", 2019, "Audi", "A4", 38500.00, "Miami, FL", "https://via.placeholder.com/300x200?text=2019+Audi", "http://example.com/7"),
    ("2021 Hyundai Elantra", 2021, "Hyundai", "Elantra", 19900.00, "Denver, CO", "https://via.placeholder.com/300x200?text=2021+Hyundai", "http://example.com/8"),
    ("2018 Mazda CX-5", 2018, "Mazda", "CX-5", 22000.00, "Seattle, WA", "https://via.placeholder.com/300x200?text=2018+Mazda", "http://example.com/9"),
    ("2017 Nissan Altima", 2017, "Nissan", "Altima", 15500.00, "Phoenix, AZ", "https://via.placeholder.com/300x200?text=2017+Nissan", "http://example.com/10"),
]

for car in test_cars:
    cur.execute("""
        INSERT IGNORE INTO cars (title, year, make, model, price, location, image_url, source_url)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """, car)

conn.commit()
cur.close()
conn.close()

print("Done: Added 10 test cars to the database!")