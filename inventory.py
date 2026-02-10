"""
==============================================
  Inventory Management - Bilingual Inline View
==============================================
"""

import tkinter as tk
from tkinter import ttk
from database import execute_query, validate_quantity
from i18n import t, get_lang
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    create_styled_button, center_window
)


class InventoryView:
    """Inline inventory management view with bilingual support."""

    def __init__(self, parent):
        self.parent = parent
        self.showing_low_only = False
        self._build_ui()

    def _build_ui(self):
        """Build the inventory view."""
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(
            header, text=t("inventory_header"),
            font=FONTS["header"], bg=COLORS["primary"], fg=COLORS["text_light"],
            pady=12
        ).pack()

        toolbar = tk.Frame(self.parent, bg=COLORS["bg_main"])
        toolbar.pack(fill="x", padx=15, pady=8)

        create_styled_button(
            toolbar, t("refresh"), self._refresh,
            color="accent", width=8, font_key="small_bold"
        ).pack(side="left", padx=3)

        create_styled_button(
            toolbar, t("add_stock"), self._add_stock,
            color="success", width=10, font_key="small_bold"
        ).pack(side="left", padx=3)

        self.filter_btn = create_styled_button(
            toolbar, t("low_stock_filter"), self._toggle_low_stock,
            color="warning", width=12, font_key="small_bold"
        )
        self.filter_btn.pack(side="left", padx=3)

        self.summary_label = tk.Label(
            toolbar, text="", font=FONTS["small"],
            bg=COLORS["bg_main"], fg=COLORS["text_muted"]
        )
        self.summary_label.pack(side="right", padx=10)

        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        columns = ("id", "name", "category", "quantity", "min_qty", "status", "last_updated")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            height=18, selectmode="browse"
        )

        self.tree.heading("id", text=t("col_id"))
        self.tree.heading("name", text=t("col_name"))
        self.tree.heading("category", text=t("col_category"))
        self.tree.heading("quantity", text=t("col_qty"))
        self.tree.heading("min_qty", text=t("col_min_qty"))
        self.tree.heading("status", text=t("col_status"))
        self.tree.heading("last_updated", text=t("col_last_updated"))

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

        self.tree.tag_configure("ok", background="#d5f5e3")
        self.tree.tag_configure("low", background="#fdebd0")
        self.tree.tag_configure("empty", background="#fadbd8")

        self._refresh()

    def _refresh(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        lang = get_lang()
        name_col = "m.name_en" if lang == "en" else "m.name"
        cat_col = "c.name" if lang == "en" else "c.name_ar"

        base_query = f"""SELECT i.id, {name_col} as display_name, m.name,
                              {cat_col} as category, i.quantity,
                              i.min_quantity, i.last_updated, m.id as menu_id
                       FROM inventory i
                       JOIN menu m ON i.menu_item_id = m.id
                       JOIN categories c ON m.category_id = c.id
                       WHERE m.is_available = 1"""

        if self.showing_low_only:
            query = base_query + " AND i.quantity <= i.min_quantity ORDER BY i.quantity ASC"
        else:
            query = base_query + " ORDER BY i.quantity ASC"

        items = execute_query(query, fetch=True)

        total_items = 0
        low_count = 0
        empty_count = 0

        for item in items:
            qty = item["quantity"]
            min_qty = item["min_quantity"]
            total_items += 1

            if qty <= 0:
                status = t("status_depleted")
                tag = "empty"
                empty_count += 1
            elif qty <= min_qty:
                status = t("status_low")
                tag = "low"
                low_count += 1
            else:
                status = t("status_available")
                tag = "ok"

            display_name = item["display_name"] or item["name"]
            self.tree.insert("", "end", values=(
                item["id"], display_name, item["category"],
                qty, min_qty, status,
                item["last_updated"] or "-"
            ), tags=(tag, str(item["menu_id"])))

        self.summary_label.config(
            text=t("inventory_summary", total=total_items, low=low_count, empty=empty_count)
        )

    def _add_stock(self):
        selected = self.tree.selection()
        if not selected:
            show_error(t("warning"), t("select_item_list"))
            return

        item_values = self.tree.item(selected[0], "values")
        item_name = item_values[1]
        menu_id = self.tree.item(selected[0], "tags")[1]

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("add_stock_title"))
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 320, 220)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["success"], height=45)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("add_stock_for", name=item_name),
                 font=FONTS["body_bold"], bg=COLORS["success"],
                 fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, pady=10)

        tk.Label(form, text=t("qty_to_add"), font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(pady=(10, 0))

        qty_entry = tk.Entry(form, font=FONTS["body"], width=15, justify="center",
                             bg=COLORS["bg_input"], relief="solid", bd=1)
        qty_entry.pack(pady=8, ipady=4)
        qty_entry.focus()

        save_btn = create_styled_button(form, t("save"), lambda: None,
                             color="success", width=15)
        save_btn.pack(pady=5)

        def save_qty():
            save_btn.config(state="disabled")
            valid, result = validate_quantity(qty_entry.get())
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(result))
                return

            execute_query(
                "UPDATE inventory SET quantity = quantity + ?, last_updated = datetime('now', 'localtime') WHERE menu_item_id=?",
                (result, int(menu_id))
            )
            show_info(t("success"), t("stock_added", qty=result, name=item_name))
            dialog.destroy()
            self._refresh()

        save_btn.config(command=save_qty)
        qty_entry.bind("<Return>", lambda e: save_qty())

    def _toggle_low_stock(self):
        self.showing_low_only = not self.showing_low_only

        if self.showing_low_only:
            self.filter_btn.config(text=t("show_all"), bg=COLORS["info"])
        else:
            self.filter_btn.config(text=t("low_stock_filter"), bg=COLORS["warning_dark"])

        self._refresh()
