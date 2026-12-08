
import sqlite3
import os

os.makedirs("data", exist_ok=True)

DB_NAME = "data/stocksense.db"


def connect():
    return sqlite3.connect(DB_NAME)


def create_tables():
    conn = connect()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            min_stock INTEGER NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            quantity INTEGER NOT NULL,
            sale_date TEXT DEFAULT CURRENT_DATE,
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    """)

    conn.commit()
    conn.close()


def add_product(name, category, quantity, price, min_stock):
    conn = connect()
    conn.execute(
        """INSERT INTO products
        (name, category, quantity, price, min_stock)
        VALUES (?, ?, ?, ?, ?)""",
        (name, category, quantity, price, min_stock)
    )
    conn.commit()
    conn.close()


def get_products():
    conn = connect()
    rows = conn.execute(
        "SELECT * FROM products ORDER BY id DESC"
    ).fetchall()
    conn.close()
    return rows


def delete_product(product_id):
    conn = connect()
    conn.execute(
        "DELETE FROM sales WHERE product_id = ?", (product_id,)
    )
    conn.execute(
        "DELETE FROM products WHERE id = ?", (product_id,)
    )
    conn.commit()
    conn.close()


def record_sale(product_id, quantity):
    conn = connect()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT quantity FROM products WHERE id = ?",
        (product_id,)
    )
    product = cursor.fetchone()

    if product and quantity > 0 and product[0] >= quantity:
        cursor.execute(
            "UPDATE products SET quantity = quantity - ? WHERE id = ?",
            (quantity, product_id)
        )
        cursor.execute(
            "INSERT INTO sales (product_id, quantity) VALUES (?, ?)",
            (product_id, quantity)
        )
        conn.commit()
        result = True
    else:
        result = False

    conn.close()
    return result


def get_sales():
    conn = connect()
    rows = conn.execute("""
        SELECT sales.id, products.name,
        sales.quantity, sales.sale_date
        FROM sales
        JOIN products ON sales.product_id = products.id
        ORDER BY sales.id DESC
    """).fetchall()
    conn.close()
    return rows


create_tables()
