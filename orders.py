"""
==============================================
  Orders & Billing - Enhanced with Transactions
==============================================
ARCHITECTURE CHANGES:
- Uses context managers for transaction-safe payment/cancellation
- Atomic inventory updates (all-or-nothing on cancel)
- Better validation before payment (empty orders, zero totals)
- Improved treeview with modern styling
- Clear order summary display
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database import execute_query, get_db
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    ask_confirm, create_styled_button
)


class OrderPanel:
    """Order management panel with billing functionality."""

    def __init__(self, parent, user_id, on_order_complete):
        self.parent = parent
        self.user_id = user_id
        self.on_order_complete = on_order_complete
        self.current_order_id = None
        self.current_table_id = None

        self._build_ui()

    def _build_ui(self):
        """Build the order panel UI."""
        # ====== Table info bar ======
        info_frame = tk.Frame(self.parent, bg=COLORS["accent"])
        info_frame.pack(fill="x", padx=8, pady=(8, 0))

        self.table_label = tk.Label(
            info_frame, text="اختر طاولة لبدء طلب",
            font=FONTS["body_bold"], bg=COLORS["accent"], fg=COLORS["text_light"],
            pady=8
        )
        self.table_label.pack()

        # ====== Order items treeview ======
        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=8, pady=5)

        columns = ("name", "qty", "price", "subtotal")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            height=10, selectmode="browse"
        )

        self.tree.heading("name", text="الصنف")
        self.tree.heading("qty", text="الكمية")
        self.tree.heading("price", text="السعر")
        self.tree.heading("subtotal", text="المجموع")

        self.tree.column("name", width=130, anchor="center")
        self.tree.column("qty", width=60, anchor="center")
        self.tree.column("price", width=70, anchor="center")
        self.tree.column("subtotal", width=80, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ====== Quantity controls ======
        qty_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        qty_frame.pack(fill="x", padx=8)

        create_styled_button(
            qty_frame, "+ زيادة", self._increase_qty,
            color="success", width=8, font_key="small_bold"
        ).pack(side="left", padx=3, pady=3)

        create_styled_button(
            qty_frame, "- إنقاص", self._decrease_qty,
            color="warning", width=8, font_key="small_bold"
        ).pack(side="left", padx=3, pady=3)

        create_styled_button(
            qty_frame, "حذف صنف", self._remove_item,
            color="danger", width=8, font_key="small_bold"
        ).pack(side="left", padx=3, pady=3)

        # ====== Total display ======
        total_frame = tk.Frame(self.parent, bg=COLORS["primary"])
        total_frame.pack(fill="x", padx=8, pady=5)

        self.total_label = tk.Label(
            total_frame, text="الإجمالي: 0.0 ل.س",
            font=FONTS["price"], bg=COLORS["primary"], fg=COLORS["text_light"],
            pady=10
        )
        self.total_label.pack()

        # ====== Action buttons ======
        action_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        action_frame.pack(fill="x", padx=8, pady=(0, 8))

        create_styled_button(
            action_frame, "دفع الفاتورة", self._pay_order,
            color="success", width=14
        ).pack(side="left", padx=3, expand=True, fill="x")

        create_styled_button(
            action_frame, "إلغاء الطلب", self._cancel_order,
            color="danger", width=14
        ).pack(side="right", padx=3, expand=True, fill="x")

    def start_order(self, table_id):
        """Start a new order or open existing one for the given table."""
        self.current_table_id = table_id

        table = execute_query(
            "SELECT * FROM tables_info WHERE id=?",
            (table_id,), fetchone=True
        )

        if table["status"] == "occupied" and table["current_order_id"]:
            # Open existing order
            self.current_order_id = table["current_order_id"]
            self.table_label.config(
                text=f"طاولة {table['table_number']} - طلب #{self.current_order_id}"
            )
            self._load_order_items()
        else:
            # Create new order
            self.current_order_id = execute_query(
                "INSERT INTO orders (table_id, user_id) VALUES (?, ?)",
                (table_id, self.user_id)
            )
            execute_query(
                "UPDATE tables_info SET status='occupied', current_order_id=? WHERE id=?",
                (self.current_order_id, table_id)
            )
            self.table_label.config(
                text=f"طاولة {table['table_number']} - طلب جديد #{self.current_order_id}"
            )
            self._clear_tree()

        self._update_total()

    def _load_order_items(self):
        """Load current order items into treeview."""
        self._clear_tree()

        items = execute_query(
            """SELECT oi.*, m.name
               FROM order_items oi
               JOIN menu m ON oi.menu_item_id = m.id
               WHERE oi.order_id = ?""",
            (self.current_order_id,), fetch=True
        )

        for item in items:
            self.tree.insert("", "end", values=(
                item["name"],
                item["quantity"],
                f"{item['unit_price']:.1f}",
                f"{item['subtotal']:.1f}"
            ), tags=(str(item["id"]),))

        self._update_total()

    def add_item(self, menu_item_id):
        """Add a menu item to the current order with inventory check."""
        if not self.current_order_id:
            show_error("تنبيه", "يرجى اختيار طاولة أولاً")
            return

        # Check stock
        stock = execute_query(
            "SELECT quantity FROM inventory WHERE menu_item_id=?",
            (menu_item_id,), fetchone=True
        )

        if not stock or stock["quantity"] <= 0:
            show_error("نفذ المخزون", "هذا الصنف غير متوفر حالياً!")
            return

        # Get item details
        item = execute_query(
            "SELECT * FROM menu WHERE id=?",
            (menu_item_id,), fetchone=True
        )

        # Check if already in order
        existing = execute_query(
            "SELECT * FROM order_items WHERE order_id=? AND menu_item_id=?",
            (self.current_order_id, menu_item_id), fetchone=True
        )

        if existing:
            new_qty = existing["quantity"] + 1
            new_subtotal = new_qty * existing["unit_price"]
            execute_query(
                "UPDATE order_items SET quantity=?, subtotal=? WHERE id=?",
                (new_qty, new_subtotal, existing["id"])
            )
        else:
            execute_query(
                "INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price, subtotal) VALUES (?, ?, ?, ?, ?)",
                (self.current_order_id, menu_item_id, 1, item["price"], item["price"])
            )

        # Deduct from inventory
        execute_query(
            "UPDATE inventory SET quantity = quantity - 1, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
            (menu_item_id,)
        )

        self._load_order_items()

    def _increase_qty(self):
        """Increase quantity of selected item."""
        selected = self.tree.selection()
        if not selected:
            show_error("تنبيه", "يرجى تحديد صنف من القائمة")
            return

        item_tag = self.tree.item(selected[0], "tags")[0]
        order_item = execute_query(
            "SELECT * FROM order_items WHERE id=?",
            (int(item_tag),), fetchone=True
        )

        stock = execute_query(
            "SELECT quantity FROM inventory WHERE menu_item_id=?",
            (order_item["menu_item_id"],), fetchone=True
        )

        if not stock or stock["quantity"] <= 0:
            show_error("نفذ المخزون", "لا يمكن زيادة الكمية - المخزون غير كافٍ!")
            return

        new_qty = order_item["quantity"] + 1
        new_subtotal = new_qty * order_item["unit_price"]
        execute_query(
            "UPDATE order_items SET quantity=?, subtotal=? WHERE id=?",
            (new_qty, new_subtotal, int(item_tag))
        )
        execute_query(
            "UPDATE inventory SET quantity = quantity - 1, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
            (order_item["menu_item_id"],)
        )
        self._load_order_items()

    def _decrease_qty(self):
        """Decrease quantity of selected item."""
        selected = self.tree.selection()
        if not selected:
            show_error("تنبيه", "يرجى تحديد صنف من القائمة")
            return

        item_tag = self.tree.item(selected[0], "tags")[0]
        order_item = execute_query(
            "SELECT * FROM order_items WHERE id=?",
            (int(item_tag),), fetchone=True
        )

        if order_item["quantity"] <= 1:
            self._remove_item()
            return

        new_qty = order_item["quantity"] - 1
        new_subtotal = new_qty * order_item["unit_price"]
        execute_query(
            "UPDATE order_items SET quantity=?, subtotal=? WHERE id=?",
            (new_qty, new_subtotal, int(item_tag))
        )
        execute_query(
            "UPDATE inventory SET quantity = quantity + 1, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
            (order_item["menu_item_id"],)
        )
        self._load_order_items()

    def _remove_item(self):
        """Remove selected item from order and restore inventory."""
        selected = self.tree.selection()
        if not selected:
            show_error("تنبيه", "يرجى تحديد صنف من القائمة")
            return

        item_tag = self.tree.item(selected[0], "tags")[0]
        order_item = execute_query(
            "SELECT * FROM order_items WHERE id=?",
            (int(item_tag),), fetchone=True
        )

        # Restore full quantity to inventory
        execute_query(
            "UPDATE inventory SET quantity = quantity + ?, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
            (order_item["quantity"], order_item["menu_item_id"])
        )

        execute_query("DELETE FROM order_items WHERE id=?", (int(item_tag),))
        self._load_order_items()

    def _pay_order(self):
        """
        Process payment using a single transaction.
        All DB updates happen atomically - either all succeed or all roll back.
        """
        if not self.current_order_id:
            show_error("تنبيه", "لا يوجد طلب حالي")
            return

        total = self._calculate_total()
        if total == 0:
            show_error("تنبيه", "الطلب فارغ!")
            return

        if not ask_confirm("تأكيد الدفع", f"إجمالي الفاتورة: {total:.1f} ل.س\n\nهل تريد تأكيد الدفع؟"):
            return

        # Transaction-safe payment
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                # Update order status
                cursor.execute(
                    "UPDATE orders SET status='paid', total=?, closed_at=datetime('now', 'localtime') WHERE id=?",
                    (total, self.current_order_id)
                )
                # Free the table
                cursor.execute(
                    "UPDATE tables_info SET status='available', current_order_id=NULL WHERE id=?",
                    (self.current_table_id,)
                )

            show_info("تم الدفع", f"تم دفع الفاتورة بنجاح\nالمبلغ: {total:.1f} ل.س")
            self._reset_order()
            self.on_order_complete()

        except Exception as e:
            show_error("خطأ", f"حدث خطأ أثناء الدفع: {str(e)}")

    def _cancel_order(self):
        """
        Cancel order and restore all inventory in a single transaction.
        Ensures atomic rollback of inventory quantities.
        """
        if not self.current_order_id:
            show_error("تنبيه", "لا يوجد طلب حالي")
            return

        if not ask_confirm("تأكيد الإلغاء", "هل أنت متأكد من إلغاء الطلب بالكامل؟"):
            return

        try:
            with get_db() as conn:
                cursor = conn.cursor()

                # Get all items to restore
                cursor.execute(
                    "SELECT menu_item_id, quantity FROM order_items WHERE order_id=?",
                    (self.current_order_id,)
                )
                items = cursor.fetchall()

                # Restore inventory for each item (atomic)
                for item in items:
                    cursor.execute(
                        "UPDATE inventory SET quantity = quantity + ?, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
                        (item["quantity"], item["menu_item_id"])
                    )

                # Update order status
                cursor.execute(
                    "UPDATE orders SET status='cancelled', closed_at=datetime('now', 'localtime') WHERE id=?",
                    (self.current_order_id,)
                )

                # Free the table
                cursor.execute(
                    "UPDATE tables_info SET status='available', current_order_id=NULL WHERE id=?",
                    (self.current_table_id,)
                )

            show_info("تم الإلغاء", "تم إلغاء الطلب وإعادة المخزون")
            self._reset_order()
            self.on_order_complete()

        except Exception as e:
            show_error("خطأ", f"حدث خطأ أثناء الإلغاء: {str(e)}")

    def _calculate_total(self):
        """Calculate total for current order."""
        result = execute_query(
            "SELECT COALESCE(SUM(subtotal), 0) as total FROM order_items WHERE order_id=?",
            (self.current_order_id,), fetchone=True
        )
        return result["total"] if result else 0

    def _update_total(self):
        """Update total display."""
        if self.current_order_id:
            total = self._calculate_total()
            self.total_label.config(text=f"الإجمالي: {total:.1f} ل.س")
        else:
            self.total_label.config(text="الإجمالي: 0.0 ل.س")

    def _clear_tree(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

    def _reset_order(self):
        """Reset the order panel to empty state."""
        self.current_order_id = None
        self.current_table_id = None
        self._clear_tree()
        self.table_label.config(text="اختر طاولة لبدء طلب")
        self.total_label.config(text="الإجمالي: 0.0 ل.س")
