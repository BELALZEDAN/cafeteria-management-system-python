"""
==============================================
  Inventory Management - Inline View
==============================================
ARCHITECTURE CHANGES:
- Now renders as inline panel (not popup) for sidebar navigation
- Uses context manager for stock updates
- Visual stock level bars/indicators
- Quick add stock with validation
- Filterable view (all / low stock only)
"""

import tkinter as tk
from tkinter import ttk
from database import execute_query, validate_quantity
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    create_styled_button, center_window
)


class InventoryView:
    """Inline inventory management view (replaces popup window)."""

    def __init__(self, parent):
        self.parent = parent
        self.showing_low_only = False
        self._build_ui()

    def _build_ui(self):
        """Build the inventory view."""
        # ====== Header ======
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(
            header, text="إدارة المخزون",
            font=FONTS["header"], bg=COLORS["primary"], fg=COLORS["text_light"],
            pady=12
        ).pack()

        # ====== Toolbar ======
        toolbar = tk.Frame(self.parent, bg=COLORS["bg_main"])
        toolbar.pack(fill="x", padx=15, pady=8)

        create_styled_button(
            toolbar, "تحديث", self._refresh,
            color="accent", width=8, font_key="small_bold"
        ).pack(side="left", padx=3)

        create_styled_button(
            toolbar, "إضافة كمية", self._add_stock,
            color="success", width=10, font_key="small_bold"
        ).pack(side="left", padx=3)

        self.filter_btn = create_styled_button(
            toolbar, "مخزون منخفض", self._toggle_low_stock,
            color="warning", width=12, font_key="small_bold"
        )
        self.filter_btn.pack(side="left", padx=3)

        # Stock summary label
        self.summary_label = tk.Label(
            toolbar, text="", font=FONTS["small"],
            bg=COLORS["bg_main"], fg=COLORS["text_muted"]
        )
        self.summary_label.pack(side="right", padx=10)

        # ====== Inventory table ======
        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        columns = ("id", "name", "category", "quantity", "min_qty", "status", "last_updated")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            height=18, selectmode="browse"
        )

        self.tree.heading("id", text="#")
        self.tree.heading("name", text="الصنف")
        self.tree.heading("category", text="التصنيف")
        self.tree.heading("quantity", text="الكمية")
        self.tree.heading("min_qty", text="الحد الأدنى")
        self.tree.heading("status", text="الحالة")
        self.tree.heading("last_updated", text="آخر تحديث")

        self.tree.column("id", width=40, anchor="center")
        self.tree.column("name", width=140, anchor="center")
        self.tree.column("category", width=90, anchor="center")
        self.tree.column("quantity", width=80, anchor="center")
        self.tree.column("min_qty", width=85, anchor="center")
        self.tree.column("status", width=90, anchor="center")
        self.tree.column("last_updated", width=140, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Row color tags
        self.tree.tag_configure("ok", background="#d5f5e3")
        self.tree.tag_configure("low", background="#fdebd0")
        self.tree.tag_configure("empty", background="#fadbd8")

        self._refresh()

    def _refresh(self):
        """Reload inventory data."""
        for item in self.tree.get_children():
            self.tree.delete(item)

        if self.showing_low_only:
            query = """SELECT i.id, m.name, c.name_ar as category, i.quantity,
                              i.min_quantity, i.last_updated, m.id as menu_id
                       FROM inventory i
                       JOIN menu m ON i.menu_item_id = m.id
                       JOIN categories c ON m.category_id = c.id
                       WHERE m.is_available = 1 AND i.quantity <= i.min_quantity
                       ORDER BY i.quantity ASC"""
            items = execute_query(query, fetch=True)
        else:
            query = """SELECT i.id, m.name, c.name_ar as category, i.quantity,
                              i.min_quantity, i.last_updated, m.id as menu_id
                       FROM inventory i
                       JOIN menu m ON i.menu_item_id = m.id
                       JOIN categories c ON m.category_id = c.id
                       WHERE m.is_available = 1
                       ORDER BY i.quantity ASC"""
            items = execute_query(query, fetch=True)

        total_items = 0
        low_count = 0
        empty_count = 0

        for item in items:
            qty = item["quantity"]
            min_qty = item["min_quantity"]
            total_items += 1

            if qty <= 0:
                status = "نفذ"
                tag = "empty"
                empty_count += 1
            elif qty <= min_qty:
                status = "منخفض"
                tag = "low"
                low_count += 1
            else:
                status = "متوفر"
                tag = "ok"

            self.tree.insert("", "end", values=(
                item["id"], item["name"], item["category"],
                qty, min_qty, status,
                item["last_updated"] or "-"
            ), tags=(tag, str(item["menu_id"])))

        # Update summary
        self.summary_label.config(
            text=f"الإجمالي: {total_items} | منخفض: {low_count} | نفذ: {empty_count}"
        )

    def _add_stock(self):
        """Add stock to selected item with validation."""
        selected = self.tree.selection()
        if not selected:
            show_error("تنبيه", "يرجى تحديد صنف من القائمة")
            return

        item_values = self.tree.item(selected[0], "values")
        item_name = item_values[1]
        menu_id = self.tree.item(selected[0], "tags")[1]

        # Dialog
        dialog = tk.Toplevel(self.parent)
        dialog.title("إضافة كمية")
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 320, 220)
        dialog.grab_set()

        # Header
        header = tk.Frame(dialog, bg=COLORS["success"], height=45)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"إضافة كمية لـ: {item_name}",
                 font=FONTS["body_bold"], bg=COLORS["success"],
                 fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, pady=10)

        tk.Label(form, text="الكمية المضافة:", font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(pady=(10, 0))

        qty_entry = tk.Entry(form, font=FONTS["body"], width=15, justify="center",
                             bg=COLORS["bg_input"], relief="solid", bd=1)
        qty_entry.pack(pady=8, ipady=4)
        qty_entry.focus()

        def save_qty():
            valid, result = validate_quantity(qty_entry.get())
            if not valid:
                show_error("خطأ", result)
                return

            execute_query(
                "UPDATE inventory SET quantity = quantity + ?, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
                (result, int(menu_id))
            )
            show_info("نجاح", f"تم إضافة {result} وحدة لـ {item_name}")
            dialog.destroy()
            self._refresh()

        create_styled_button(form, "حفظ", save_qty,
                             color="success", width=15).pack(pady=5)
        qty_entry.bind("<Return>", lambda e: save_qty())

    def _toggle_low_stock(self):
        """Toggle between showing all items and low-stock only."""
        self.showing_low_only = not self.showing_low_only

        if self.showing_low_only:
            self.filter_btn.config(text="عرض الكل", bg=COLORS["info"])
        else:
            self.filter_btn.config(text="مخزون منخفض", bg=COLORS["warning_dark"])

        self._refresh()
