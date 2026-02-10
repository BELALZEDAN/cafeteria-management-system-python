"""
==============================================
  Database Layer - Enhanced with ERP Tables
==============================================
ARCHITECTURE CHANGES:
- Context manager (get_db) for safe connection handling
- Automatic commit/rollback with transaction support
- Input validation helpers returning translation keys
- All queries use parameterized statements (SQL injection safe)
- Foreign keys enforced via PRAGMA
- NEW: 8 ERP tables (invoices, employees, maintenance, hospitality)
- NEW: name_en column on menu for bilingual display
"""

import sqlite3
import hashlib
import os
import re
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
#  Input Validation Helpers (return translation keys)
# ==================================================

def validate_price(price_text):
    """
    Validate a price string. Returns (True, float_value) or (False, translation_key).
    Ensures price is a positive number.
    """
    try:
        price = float(price_text)
        if price <= 0:
            return False, "price_positive"
        return True, price
    except (ValueError, TypeError):
        return False, "price_invalid"


def validate_quantity(qty_text):
    """
    Validate a quantity string. Returns (True, int_value) or (False, translation_key).
    Ensures quantity is a positive integer.
    """
    try:
        qty = int(qty_text)
        if qty <= 0:
            return False, "qty_positive"
        return True, qty
    except (ValueError, TypeError):
        return False, "qty_invalid"


def validate_not_empty(**fields):
    """
    Validate that all named fields are non-empty strings.
    Returns (True, None) or (False, translation_key).
    """
    for name, value in fields.items():
        if not value or not str(value).strip():
            return False, "field_required"
    return True, None


def validate_date(date_text):
    """
    Validate a date string in YYYY-MM-DD format.
    Returns (True, date_text) or (False, translation_key).
    """
    if not date_text or not re.match(r'^\d{4}-\d{2}-\d{2}$', str(date_text).strip()):
        return False, "date_invalid"
    try:
        datetime.strptime(str(date_text).strip(), "%Y-%m-%d")
        return True, str(date_text).strip()
    except ValueError:
        return False, "date_invalid"


def validate_currency(amount_text):
    """
    Validate a currency/amount string (non-negative number).
    Returns (True, float_value) or (False, translation_key).
    """
    try:
        amount = float(amount_text)
        if amount < 0:
            return False, "currency_invalid"
        return True, amount
    except (ValueError, TypeError):
        return False, "currency_invalid"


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

        # ====== Menu Items (with name_en for bilingual) ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS menu (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                name_en TEXT DEFAULT '',
                category_id INTEGER NOT NULL,
                price REAL NOT NULL,
                is_available INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (category_id) REFERENCES categories(id)
            )
        """)

        # Add name_en column if migrating from old schema
        try:
            cursor.execute("SELECT name_en FROM menu LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE menu ADD COLUMN name_en TEXT DEFAULT ''")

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

        # ==================================================
        #  NEW ERP Tables
        # ==================================================

        # ====== Invoices ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trader_name TEXT NOT NULL,
                goods_category TEXT DEFAULT '',
                total_amount REAL NOT NULL DEFAULT 0,
                amount_paid REAL NOT NULL DEFAULT 0,
                balance_due REAL NOT NULL DEFAULT 0,
                due_date TEXT,
                status TEXT DEFAULT 'unpaid' CHECK(status IN ('unpaid', 'partially_paid', 'fully_paid', 'overdue')),
                notes TEXT DEFAULT '',
                created_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                updated_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
        """)

        # ====== Invoice Items ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                description TEXT NOT NULL,
                quantity REAL NOT NULL DEFAULT 1,
                unit_cost REAL NOT NULL DEFAULT 0,
                subtotal REAL NOT NULL DEFAULT 0,
                FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE
            )
        """)

        # ====== Invoice Payments ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoice_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                payment_date TEXT DEFAULT (datetime('now', 'localtime')),
                notes TEXT DEFAULT '',
                recorded_by INTEGER,
                FOREIGN KEY (invoice_id) REFERENCES invoices(id),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # ====== Employees ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                role TEXT DEFAULT '',
                base_salary REAL NOT NULL DEFAULT 0,
                payment_cycle TEXT DEFAULT 'monthly' CHECK(payment_cycle IN ('daily', 'weekly', 'monthly')),
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)

        # ====== Salary Payments ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS salary_payments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                period_start TEXT,
                period_end TEXT,
                payment_date TEXT DEFAULT (datetime('now', 'localtime')),
                payment_type TEXT DEFAULT 'full',
                notes TEXT DEFAULT '',
                recorded_by INTEGER,
                FOREIGN KEY (employee_id) REFERENCES employees(id),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # Migration: add payment_type column if missing
        try:
            cursor.execute("SELECT payment_type FROM salary_payments LIMIT 1")
        except sqlite3.OperationalError:
            cursor.execute("ALTER TABLE salary_payments ADD COLUMN payment_type TEXT DEFAULT 'full'")

        # ====== Employee Advances ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS employee_advances (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                employee_id INTEGER NOT NULL,
                amount REAL NOT NULL,
                advance_date TEXT DEFAULT (datetime('now', 'localtime')),
                is_deducted INTEGER DEFAULT 0,
                deducted_from_payment_id INTEGER DEFAULT NULL,
                notes TEXT DEFAULT '',
                recorded_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (employee_id) REFERENCES employees(id),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # ====== Maintenance Tickets ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS maintenance_tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                priority TEXT DEFAULT 'medium' CHECK(priority IN ('low', 'medium', 'high', 'critical')),
                cost REAL DEFAULT 0,
                status TEXT DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'resolved', 'closed')),
                created_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                resolved_at TEXT,
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
        """)

        # ====== Guest Meals ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS guest_meals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                guest_name TEXT NOT NULL,
                meal_type TEXT DEFAULT 'lunch' CHECK(meal_type IN ('breakfast', 'lunch', 'dinner', 'snack')),
                cost REAL DEFAULT 0,
                meal_date TEXT,
                notes TEXT DEFAULT '',
                recorded_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # ====== Worker Meal Plans ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS worker_meal_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                worker_name TEXT NOT NULL,
                plan_type TEXT DEFAULT 'daily' CHECK(plan_type IN ('daily', 'weekly', 'monthly')),
                daily_allocation REAL DEFAULT 0,
                start_date TEXT,
                end_date TEXT,
                is_active INTEGER DEFAULT 1,
                total_cost REAL DEFAULT 0,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            )
        """)

        # ====== Worker Meal Log ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS worker_meal_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                meal_type TEXT DEFAULT 'lunch' CHECK(meal_type IN ('breakfast', 'lunch', 'dinner', 'snack')),
                cost REAL DEFAULT 0,
                meal_date TEXT,
                recorded_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (plan_id) REFERENCES worker_meal_plans(id),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # ====== Hospitality Orders ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS hospitality_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_id INTEGER,
                order_type TEXT DEFAULT 'paid' CHECK(order_type IN ('complimentary', 'paid')),
                note TEXT NOT NULL DEFAULT '',
                total_cost REAL DEFAULT 0,
                recorded_by INTEGER,
                created_at TEXT DEFAULT (datetime('now', 'localtime')),
                FOREIGN KEY (table_id) REFERENCES tables_info(id),
                FOREIGN KEY (recorded_by) REFERENCES users(id)
            )
        """)

        # ====== Hospitality Order Items ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS hospitality_order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hospitality_order_id INTEGER NOT NULL,
                menu_item_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 1,
                unit_price REAL NOT NULL,
                subtotal REAL NOT NULL,
                FOREIGN KEY (hospitality_order_id) REFERENCES hospitality_orders(id) ON DELETE CASCADE,
                FOREIGN KEY (menu_item_id) REFERENCES menu(id)
            )
        """)

        # ====== Performance Indexes ======
        indexes = [
            "CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status)",
            "CREATE INDEX IF NOT EXISTS idx_orders_status_created ON orders(status, created_at)",
            "CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id)",
            "CREATE INDEX IF NOT EXISTS idx_invoices_status ON invoices(status)",
            "CREATE INDEX IF NOT EXISTS idx_invoices_due_date ON invoices(due_date)",
            "CREATE INDEX IF NOT EXISTS idx_salary_payments_date ON salary_payments(payment_date)",
            "CREATE INDEX IF NOT EXISTS idx_salary_payments_emp ON salary_payments(employee_id)",
            "CREATE INDEX IF NOT EXISTS idx_employee_advances_emp ON employee_advances(employee_id)",
            "CREATE INDEX IF NOT EXISTS idx_employee_advances_deducted ON employee_advances(is_deducted)",
            "CREATE INDEX IF NOT EXISTS idx_hospitality_orders_created ON hospitality_orders(created_at)",
            "CREATE INDEX IF NOT EXISTS idx_maintenance_tickets_status ON maintenance_tickets(status)",
            "CREATE INDEX IF NOT EXISTS idx_guest_meals_date ON guest_meals(meal_date)",
            "CREATE INDEX IF NOT EXISTS idx_worker_meal_log_date ON worker_meal_log(meal_date)",
        ]
        for idx_sql in indexes:
            cursor.execute(idx_sql)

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

        # (Arabic name, English name, category_id, price)
        sample_items = [
            # مشروبات (Drinks)
            ("هوت شوكلت", "Hot Chocolate", 1, 10000),
            ("ميلو", "Milo", 1, 5000),
            ("كابتشينو", "Cappuccino", 1, 5000),
            ("كافه لاتيه", "Cafe Latte", 1, 5000),
            ("اسبريسو", "Espresso", 1, 3000),
            ("امريكانو", "Americano", 1, 3000),
            ("نيسكافه", "Nescafe", 1, 4000),
            ("قهوة تركية", "Turkish Coffee", 1, 4000),
            ("قهوة فرنسية", "French Coffee", 1, 4000),
            ("شاي", "Tea", 1, 4000),
            ("زهورات", "Herbal Tea", 1, 4000),
            ("متة", "Mate", 1, 7000),
            ("شاي اخضر", "Green Tea", 1, 4000),
            ("كمون و ليمون", "Cumin & Lemon", 1, 4000),
            ("3in1", "3in1", 1, 4000),
            ("2in1", "2in1", 1, 4000),
            ("سحلب", "Sahlab", 1, 4000),
            ("عصير منغا", "Mango Juice", 1, 12000),
            ("عصير توت", "Berry Juice", 1, 12000),
            ("عصير فريز", "Strawberry Juice", 1, 12000),
            ("عصير برتقال و جزر", "Orange & Carrot Juice", 1, 12000),
            ("عصير برتقال", "Orange Juice", 1, 12000),
            ("عصير اناناس", "Pineapple Juice", 1, 12000),
            ("عصير جزر", "Carrot Juice", 1, 12000),
            ("عصير رمان", "Pomegranate Juice", 1, 12000),
            ("كوكتيل فواكه", "Fruit Cocktail", 1, 18000),
            ("كوكتيل موز حليب فريز", "Banana Milk Strawberry", 1, 18000),
            ("كوكتيل موز حليب شوكلا", "Banana Milk Chocolate", 1, 20000),
            ("كوكتيل موز حليب عسل", "Banana Milk Honey", 1, 18000),

            # وجبات (Meals)
            ("شاورما لحم", "Beef Shawarma", 2, 20.0),
            ("شاورما دجاج", "Chicken Shawarma", 2, 18.0),
            ("برجر كلاسيك", "Classic Burger", 2, 25.0),
            ("برجر دبل", "Double Burger", 2, 35.0),
            ("بيتزا صغيرة", "Small Pizza", 2, 30.0),
            ("بيتزا كبيرة", "Large Pizza", 2, 45.0),
            ("سندويش فلافل", "Falafel Sandwich", 2, 12.0),
            ("سندويش كبدة", "Liver Sandwich", 2, 15.0),

            # معجنات (Desserts)
            ("كنافة", "Kunafa", 3, 15.0),
            ("بسبوسة", "Basbousa", 3, 10.0),
            ("كيك شوكولاتة", "Chocolate Cake", 3, 18.0),
            ("آيس كريم", "Ice Cream", 3, 8.0),
            ("كريم كراميل", "Creme Caramel", 3, 12.0),
        ]
        for name, name_en, cat_id, price in sample_items:
            cursor.execute(
                "INSERT INTO menu (name, name_en, category_id, price) VALUES (?, ?, ?, ?)",
                (name, name_en, cat_id, price)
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
    print("Database initialized successfully!")
