"""
==============================================
  Database Layer - Enhanced with Context Managers
==============================================
ARCHITECTURE CHANGES:
- Context manager (get_db) for safe connection handling
- Automatic commit/rollback with transaction support
- Input validation helpers for business rules
- All queries use parameterized statements (SQL injection safe)
- Foreign keys enforced via PRAGMA
"""

import sqlite3
import hashlib
import os
from contextlib import contextmanager
from datetime import datetime

# ====== Database Path ======
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cafeteria.db")


def get_connection():
    """Create a raw SQLite connection (use get_db() context manager instead)."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def get_db():
    """
    Context manager for safe database access.
    Automatically commits on success, rolls back on error, and closes connection.

    Usage:
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT ...")
    """
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_password(password):
    """Hash password using SHA-256."""
    return hashlib.sha256(password.encode()).hexdigest()


# ==================================================
#  Input Validation Helpers
# ==================================================

def validate_price(price_text):
    """
    Validate a price string. Returns (True, float_value) or (False, error_message).
    Ensures price is a positive number.
    """
    try:
        price = float(price_text)
        if price <= 0:
            return False, "السعر يجب أن يكون أكبر من صفر"
        return True, price
    except (ValueError, TypeError):
        return False, "السعر يجب أن يكون رقماً صحيحاً"


def validate_quantity(qty_text):
    """
    Validate a quantity string. Returns (True, int_value) or (False, error_message).
    Ensures quantity is a positive integer.
    """
    try:
        qty = int(qty_text)
        if qty <= 0:
            return False, "الكمية يجب أن تكون أكبر من صفر"
        return True, qty
    except (ValueError, TypeError):
        return False, "الكمية يجب أن تكون رقماً صحيحاً"


def validate_not_empty(**fields):
    """
    Validate that all named fields are non-empty strings.
    Returns (True, None) or (False, error_message).
    """
    for name, value in fields.items():
        if not value or not str(value).strip():
            return False, f"حقل {name} مطلوب"
    return True, None


# ==================================================
#  Database Initialization
# ==================================================

def initialize_database():
    """Create all tables and seed default data if empty."""
    with get_db() as conn:
        cursor = conn.cursor()

        # ====== Users table ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'cashier')),
                full_name TEXT NOT NULL,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)

        # ====== Tables (30 tables) ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tables_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_number INTEGER UNIQUE NOT NULL,
                status TEXT DEFAULT 'available' CHECK(status IN ('available', 'occupied')),
                current_order_id INTEGER DEFAULT NULL
            )
        """)

        # ====== Menu Categories ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                name_ar TEXT NOT NULL
            )
        """)

        # ====== Menu Items ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS menu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category_id INTEGER NOT NULL,
                price REAL NOT NULL,
                is_available INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)

        # ====== Orders ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_id INTEGER,
                user_id INTEGER NOT NULL,
                status TEXT DEFAULT 'active' CHECK(status IN ('active', 'paid', 'cancelled')),
                total REAL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                closed_at TEXT,
                FOREIGN KEY (table_id) REFERENCES tables_info(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ====== Order Items ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                menu_item_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL,
                subtotal REAL NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (menu_item_id) REFERENCES menu(id)
            )
        """)

        # ====== Inventory ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                menu_item_id INTEGER UNIQUE NOT NULL,
                quantity INTEGER DEFAULT 0,
                min_quantity INTEGER DEFAULT 5,
                last_updated TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (menu_item_id) REFERENCES menu(id)
            )
        """)

        # Seed initial data
        _seed_data(conn)


def _seed_data(conn):
    """Insert default data (runs only once when tables are empty)."""
    cursor = conn.cursor()

    # ---- Default users ----
    cursor.execute("SELECT COUNT(*) FROM users")
    if cursor.fetchone()[0] == 0:
        cursor.execute(
            "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
            ("admin", hash_password("admin123"), "admin", "مدير النظام")
        )
        cursor.execute(
            "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
            ("cashier", hash_password("cash123"), "cashier", "الكاشير")
        )

    # ---- 30 tables ----
    cursor.execute("SELECT COUNT(*) FROM tables_info")
    if cursor.fetchone()[0] == 0:
        for i in range(1, 31):
            cursor.execute("INSERT INTO tables_info (table_number) VALUES (?)", (i,))

    # ---- Categories + Menu Items ----
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] == 0:
        categories = [
            ("drinks", "مشروبات"),
            ("meals", "وجبات"),
            ("desserts", "معجنات"),
        ]
        cursor.executemany(
            "INSERT INTO categories (name, name_ar) VALUES (?, ?)", categories
        )

        sample_items = [
            # مشروبات (Drinks)
            ("هوت شوكلت", 1, 10000),
            ("ميلو", 1, 5000),
            ("كابتشينو", 1, 5000),
            ("كافه لاتيه", 1, 5000),
            ("اسبريسو", 1, 3000),
            ("امريكانو", 1, 3000),
            ("نيسكافه", 1, 4000),
            ("قهوة تركية", 1, 4000),
            ("قهوة فرنسية", 1, 4000),
            ("شاي ", 1, 4000),
            ("زهورات ", 1, 4000),
            ("متة ", 1, 7000),
            ("شاي اخضر ", 1, 4000),
            ("كمون و ليمون", 1, 4000),
            ("3in1", 1, 4000),
            ("2in1", 1, 4000),
            ("سحلب", 1, 4000),
            ("عصير منغا", 1, 12000),
            ("عصير توت", 1, 12000),
            ("عصير فريز", 1, 12000),
            ("عصير برتقال و جزر", 1, 12000),
            ("عصير برتقال", 1, 12000),
            ("عصير اناناس", 1, 12000),
            ("عصير جزر", 1, 12000),
            ("عصير رمان", 1, 12000),
            ("كوكتيل فواكه", 1, 18000),
            ("كوكتيل موز حليب فريز", 1, 18000),
            ("كوكتيل موز حليب شوكلا", 1, 20000),
            ("كوكتيل موز حليب عسل", 1, 18000),

            # وجبات (Meals)
            ("شاورما لحم", 2, 20.0),
            ("شاورما دجاج", 2, 18.0),
            ("برجر كلاسيك", 2, 25.0),
            ("برجر دبل", 2, 35.0),
            ("بيتزا صغيرة", 2, 30.0),
            ("بيتزا كبيرة", 2, 45.0),
            ("سندويش فلافل", 2, 12.0),
            ("سندويش كبدة", 2, 15.0),
            # معجنات 
            ("كنافة", 3, 15.0),
            ("بسبوسة", 3, 10.0),
            ("كيك شوكولاتة", 3, 18.0),
            ("آيس كريم", 3, 8.0),
            ("كريم كراميل", 3, 12.0),
        ]
        for name, cat_id, price in sample_items:
            cursor.execute(
                "INSERT INTO menu (name, category_id, price) VALUES (?, ?, ?)",
                (name, cat_id, price)
            )

        # Default inventory (50 units each)
        cursor.execute("SELECT id FROM menu")
        for row in cursor.fetchall():
            cursor.execute(
                "INSERT INTO inventory (menu_item_id, quantity) VALUES (?, ?)",
                (row[0], 50)
            )


# ==================================================
#  Generic Query Helper (uses context manager)
# ==================================================

def execute_query(query, params=(), fetch=False, fetchone=False):
    """
    Execute a query with automatic connection management.
    - fetch=True:    return all rows
    - fetchone=True: return single row
    - otherwise:     return lastrowid (for INSERT) or None
    """
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        if fetch:
            return cursor.fetchall()
        elif fetchone:
            return cursor.fetchone()
        else:
            return cursor.lastrowid


# ====== CLI test ======
if __name__ == "__main__":
    initialize_database()
    print("تم إنشاء قاعدة البيانات بنجاح!")
