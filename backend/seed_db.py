"""
AegisQL Database Seeder — creates and populates the e-commerce analytics schema.
Run once: python -m backend.seed_db
"""

import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "aegisql.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    signup_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL CHECK(price > 0)
);

CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    order_date DATE NOT NULL,
    total_amount REAL NOT NULL CHECK(total_amount >= 0),
    FOREIGN KEY (customer_id) REFERENCES customers(id)
);

CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
"""

# ── Seed Data ──────────────────────────────────────────────────────────

FIRST_NAMES = [
    "Aarav", "Priya", "Rohan", "Ananya", "Vikram", "Sneha", "Arjun", "Meera",
    "Karthik", "Divya", "Rahul", "Ishita", "Aditya", "Neha", "Siddharth",
    "Pooja", "Amit", "Kavya", "Rajesh", "Tanvi", "Suresh", "Riya", "Mohan",
    "Lakshmi", "Deepak", "Swati", "Nikhil", "Anjali", "Gaurav", "Madhuri",
    "Harish", "Shruti", "Pranav", "Bhavna", "Varun", "Komal", "Tushar",
    "Naina", "Akash", "Pallavi", "Manish", "Jyoti", "Vishal", "Chitra",
    "Ashwin", "Rina", "Tarun", "Simran", "Ravi", "Preeti",
]

LAST_NAMES = [
    "Sharma", "Patel", "Gupta", "Singh", "Kumar", "Verma", "Joshi", "Mehta",
    "Reddy", "Nair", "Iyer", "Rao", "Das", "Chopra", "Malhotra", "Bhat",
    "Kapoor", "Agarwal", "Mishra", "Saxena",
]

CITIES = [
    "Mumbai", "Delhi", "Bangalore", "Hyderabad", "Chennai",
    "Kolkata", "Pune", "Ahmedabad", "Jaipur", "Lucknow",
    "Surat", "Chandigarh", "Kochi", "Indore", "Nagpur",
]

PRODUCTS = [
    ("Wireless Mouse", "Electronics", 29.99),
    ("Mechanical Keyboard", "Electronics", 89.99),
    ("USB-C Hub", "Electronics", 45.00),
    ("Noise Cancelling Headphones", "Electronics", 199.99),
    ("Webcam HD", "Electronics", 59.99),
    ("Monitor Stand", "Accessories", 34.99),
    ("Laptop Sleeve 15\"", "Accessories", 24.99),
    ("Desk Lamp LED", "Accessories", 42.00),
    ("Ergonomic Chair", "Furniture", 349.99),
    ("Standing Desk", "Furniture", 499.99),
    ("Desk Organizer", "Furniture", 19.99),
    ("Bookshelf", "Furniture", 129.99),
    ("Python Crash Course", "Books", 39.99),
    ("Clean Code", "Books", 34.99),
    ("Designing Data-Intensive Apps", "Books", 49.99),
    ("The Pragmatic Programmer", "Books", 44.99),
    ("Water Bottle 1L", "Lifestyle", 14.99),
    ("Backpack Pro", "Lifestyle", 79.99),
    ("Notebook A5", "Lifestyle", 9.99),
    ("Whiteboard Markers Set", "Lifestyle", 12.99),
    ("Bluetooth Speaker", "Electronics", 69.99),
    ("Phone Stand", "Accessories", 15.99),
    ("Cable Management Kit", "Accessories", 22.99),
    ("Portable Charger 20000mAh", "Electronics", 39.99),
    ("Yoga Mat", "Lifestyle", 29.99),
]


def seed(db_path: str | Path = DB_PATH) -> None:
    """Create schema and populate with deterministic seed data."""
    random.seed(42)
    db_path = Path(db_path)

    # Remove existing DB for clean seed
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_SQL)

    # ── Customers ──────────────────────────────────────────────────────
    base_date = datetime(2023, 1, 1)
    customers = []
    for i in range(50):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        name = f"{first} {last}"
        city = random.choice(CITIES)
        signup = base_date + timedelta(days=random.randint(0, 730))
        customers.append((name, city, signup.strftime("%Y-%m-%d")))

    conn.executemany(
        "INSERT INTO customers (name, city, signup_date) VALUES (?, ?, ?)",
        customers,
    )

    # ── Products ───────────────────────────────────────────────────────
    for name, category, price in PRODUCTS:
        conn.execute(
            "INSERT INTO products (name, category, price) VALUES (?, ?, ?)",
            (name, category, price),
        )

    # ── Orders + Order Items ───────────────────────────────────────────
    order_id = 0
    for _ in range(120):
        customer_id = random.randint(1, 50)
        order_date = base_date + timedelta(days=random.randint(0, 730))

        # Pick 1-5 products for this order
        num_items = random.randint(1, 5)
        chosen_products = random.sample(range(1, len(PRODUCTS) + 1), num_items)

        total = 0.0
        items = []
        for pid in chosen_products:
            qty = random.randint(1, 4)
            price = PRODUCTS[pid - 1][2]
            total += price * qty
            items.append((pid, qty))

        total = round(total, 2)
        conn.execute(
            "INSERT INTO orders (customer_id, order_date, total_amount) VALUES (?, ?, ?)",
            (customer_id, order_date.strftime("%Y-%m-%d"), total),
        )
        order_id += 1

        for pid, qty in items:
            conn.execute(
                "INSERT INTO order_items (order_id, product_id, quantity) VALUES (?, ?, ?)",
                (order_id, pid, qty),
            )

    conn.commit()

    # ── Summary ────────────────────────────────────────────────────────
    cursor = conn.cursor()
    for table in ["customers", "products", "orders", "order_items"]:
        count = cursor.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]  # noqa: S608
        print(f"  {table}: {count} rows")

    conn.close()
    print(f"\nDatabase seeded at: {db_path}")


if __name__ == "__main__":
    seed()
