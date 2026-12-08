
import sqlite3
import os
import math
from contextlib import contextmanager

# Create database folder
os.makedirs("data", exist_ok=True)

DB_NAME = "data/stocksense.db"


@contextmanager
def connect():
    conn = sqlite3.connect(DB_NAME, timeout=15)
    conn.execute("PRAGMA foreign_keys = ON")

    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_tables():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT,
                quantity INTEGER NOT NULL CHECK(quantity >= 0),
                price REAL NOT NULL CHECK(price >= 0),
                min_stock INTEGER NOT NULL CHECK(min_stock >= 0)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS sales (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0),
                sale_date TEXT DEFAULT CURRENT_DATE,
                FOREIGN KEY(product_id) REFERENCES products(id)
            )
        """)


def add_product(name, category, quantity, price, min_stock):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Product name cannot be empty.")

    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise ValueError("Quantity must be a whole number.")

    if isinstance(min_stock, bool) or not isinstance(min_stock, int):
        raise ValueError("Minimum stock must be a whole number.")

    if quantity < 0 or min_stock < 0:
        raise ValueError("Stock values cannot be negative.")

    if isinstance(price, bool) or not isinstance(price, (int, float)):
        raise ValueError("Enter a valid price.")

    if not math.isfinite(price) or price < 0:
        raise ValueError("Price must be a valid non-negative number.")

    with connect() as conn:
        conn.execute("""
            INSERT INTO products
            (name, category, quantity, price, min_stock)
            VALUES (?, ?, ?, ?, ?)
        """, (
            name.strip(),
            category.strip() if category else "",
            quantity,
            price,
            min_stock
        ))


def get_products():
    with connect() as conn:
        return conn.execute("""
            SELECT id, name, category, quantity, price, min_stock
            FROM products
            ORDER BY id DESC
        """).fetchall()


def delete_product(product_id):
    with connect() as conn:
        # Remove related sales before deleting the product.
        conn.execute(
            "DELETE FROM sales WHERE product_id = ?",
            (product_id,)
        )

        cursor = conn.execute(
            "DELETE FROM products WHERE id = ?",
            (product_id,)
        )

        return cursor.rowcount > 0


def record_sale(product_id, quantity):
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        return False

    if quantity <= 0:
        return False

    with connect() as conn:
        conn.execute("BEGIN IMMEDIATE")

        cursor = conn.execute("""
            UPDATE products
            SET quantity = quantity - ?
            WHERE id = ? AND quantity >= ?
        """, (quantity, product_id, quantity))

        if cursor.rowcount != 1:
            return False

        conn.execute("""
            INSERT INTO sales (product_id, quantity)
            VALUES (?, ?)
        """, (product_id, quantity))

    return True


def get_sales():
    with connect() as conn:
        return conn.execute("""
            SELECT
                sales.id,
                products.name,
                sales.quantity,
                sales.sale_date
            FROM sales
            INNER JOIN products
                ON sales.product_id = products.id
            ORDER BY sales.id DESC
        """).fetchall()


def get_product_sales(product_id):
    with connect() as conn:
        return conn.execute("""
            SELECT sale_date, SUM(quantity)
            FROM sales
            WHERE product_id = ?
              AND sale_date >= date('now', '-6 days')
            GROUP BY sale_date
            ORDER BY sale_date
        """, (product_id,)).fetchall()


def get_total_sales_quantity():
    with connect() as conn:
        result = conn.execute("""
            SELECT COALESCE(SUM(quantity), 0)
            FROM sales
        """).fetchone()

        return result[0]


create_tables()
