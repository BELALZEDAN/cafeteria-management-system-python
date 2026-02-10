"""
==============================================
  Hospitality Module - Orders, Worker Plans & Expenses
==============================================
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database import execute_query, get_db, validate_not_empty, validate_currency, validate_date
from i18n import t, get_lang
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    create_styled_button, create_stat_card, center_window
)


class HospitalityView:
    """Hospitality orders with table linking, worker meal plans, and expense tracking."""

    def __init__(self, parent, user_id):
        self.parent = parent
        self.user_id = user_id
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(header, text=t("hospitality_header"),
                 font=FONTS["header"], bg=COLORS["primary"],
                 fg=COLORS["text_light"], pady=12).pack()

        # Notebook tabs
        notebook = ttk.Notebook(self.parent)
        notebook.pack(fill="both", expand=True, padx=15, pady=(5, 15))

        orders_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        worker_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        expense_tab = tk.Frame(notebook, bg=COLORS["bg_card"])

        notebook.add(orders_tab, text=f"  {t('guest_meals_tab')}  ")
        notebook.add(worker_tab, text=f"  {t('worker_plans_tab')}  ")
        notebook.add(expense_tab, text=f"  {t('expense_tab')}  ")

        self._build_hospitality_orders_tab(orders_tab)
        self._build_worker_plans_tab(worker_tab)
        self._build_expense_tab(expense_tab)

    # ==================================================
    #  Tab 1 - Hospitality Orders
    # ==================================================

    def _build_hospitality_orders_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("new_hospitality_order"), self._show_create_hospitality_order,
                             color="accent", width=18, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self._load_hospitality_orders,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "table", "order_type", "total", "note", "date")
        self.orders_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("table", "col_table_num", 80),
                             ("order_type", "col_order_type", 100), ("total", "col_total", 100),
                             ("note", "col_note", 200), ("date", "col_date", 140)]:
            self.orders_tree.heading(col, text=t(key))
            self.orders_tree.column(col, width=w, anchor="center")

        self.orders_tree.tag_configure("complimentary", background="#fef9e7")
        self.orders_tree.tag_configure("paid", background="#d5f5e3")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.orders_tree.yview)
        self.orders_tree.configure(yscrollcommand=scrollbar.set)
        self.orders_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _load_hospitality_orders(self):
        for item in self.orders_tree.get_children():
            self.orders_tree.delete(item)

        currency = t("currency")
        type_map = {"complimentary": t("complimentary"), "paid": t("paid_order")}

        orders = execute_query(
            """SELECT ho.*, t.table_number
               FROM hospitality_orders ho
               LEFT JOIN tables_info t ON ho.table_id = t.id
               ORDER BY ho.created_at DESC""", fetch=True)

        for order in orders:
            table_text = str(order["table_number"]) if order["table_number"] else "-"
            tag = order["order_type"] if order["order_type"] in ("complimentary", "paid") else ""
            self.orders_tree.insert("", "end", values=(
                order["id"], table_text,
                type_map.get(order["order_type"], order["order_type"]),
                f"{order['total_cost']:.0f} {currency}",
                (order["note"] or "")[:50], order["created_at"] or "-"
            ), tags=(tag,))

    def _show_create_hospitality_order(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(t("new_hospitality_order"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 700, 600)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("new_hospitality_order"), font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=15, pady=10)

        # Top row: table + type + note
        top_row = tk.Frame(form, bg=COLORS["bg_card"])
        top_row.pack(fill="x", pady=(0, 8))

        tk.Label(top_row, text=t("select_table_hosp"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left")
        table_var = tk.StringVar()
        table_combo = ttk.Combobox(top_row, textvariable=table_var, font=FONTS["body"],
                                    state="readonly", width=6)
        table_combo["values"] = [str(i) for i in range(1, 31)]
        table_combo.set("1")
        table_combo.pack(side="left", padx=(4, 15))

        tk.Label(top_row, text=t("order_type"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left")
        order_type_var = tk.StringVar(value="paid")
        tk.Radiobutton(top_row, text=t("paid_order"), variable=order_type_var, value="paid",
                       font=FONTS["small"], bg=COLORS["bg_card"]).pack(side="left", padx=4)
        tk.Radiobutton(top_row, text=t("complimentary"), variable=order_type_var, value="complimentary",
                       font=FONTS["small"], bg=COLORS["bg_card"]).pack(side="left", padx=4)

        note_row = tk.Frame(form, bg=COLORS["bg_card"])
        note_row.pack(fill="x", pady=(0, 8))
        tk.Label(note_row, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left")
        note_entry = tk.Entry(note_row, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1, width=50)
        note_entry.pack(side="left", padx=4, fill="x", expand=True, ipady=3)

        # Menu picker area
        menu_frame = tk.LabelFrame(form, text=t("add_menu_items"), font=FONTS["body_bold"],
                                    bg=COLORS["bg_card"], fg=COLORS["text_dark"])
        menu_frame.pack(fill="both", expand=True, pady=(0, 5))

        # Category tabs
        cat_bar = tk.Frame(menu_frame, bg=COLORS["bg_card"])
        cat_bar.pack(fill="x", padx=5, pady=4)

        categories = execute_query("SELECT * FROM categories ORDER BY id", fetch=True)
        cat_colors = [COLORS["danger"], COLORS["success"], COLORS["info"]]
        cat_buttons = {}
        current_cat = [None]

        # Items list for order
        items_list = []  # list of dicts: {menu_item_id, name, price, quantity}

        # Menu items display
        menu_items_frame = tk.Frame(menu_frame, bg=COLORS["bg_card"])
        menu_items_frame.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        # Selected items display
        selected_frame = tk.LabelFrame(form, text=t("selected_items"), font=FONTS["body_bold"],
                                        bg=COLORS["bg_card"], fg=COLORS["text_dark"])
        selected_frame.pack(fill="x", pady=(0, 5))

        selected_tree = ttk.Treeview(selected_frame, columns=("name", "qty", "price", "subtotal"),
                                      show="headings", height=4, selectmode="browse")
        for col, key, w in [("name", "col_item_name", 180), ("qty", "col_qty", 60),
                             ("price", "col_price", 80), ("subtotal", "col_subtotal", 80)]:
            selected_tree.heading(col, text=t(key))
            selected_tree.column(col, width=w, anchor="center")
        selected_tree.pack(side="left", fill="x", expand=True, padx=5, pady=3)

        remove_btn = create_styled_button(selected_frame, "−", lambda: None,
                                           color="danger", width=3, font_key="body_bold")
        remove_btn.pack(side="right", padx=5, pady=3)

        # Total label
        total_frame = tk.Frame(form, bg=COLORS["bg_card"])
        total_frame.pack(fill="x")
        currency = t("currency")
        total_label = tk.Label(total_frame, text=f"{t('col_total')}: 0 {currency}",
                               font=FONTS["subtitle"], bg=COLORS["bg_card"], fg=COLORS["accent"])
        total_label.pack(side="left", padx=5)

        def update_total():
            total = sum(item["price"] * item["quantity"] for item in items_list)
            total_label.config(text=f"{t('col_total')}: {total:.0f} {currency}")

        def refresh_selected_tree():
            for item in selected_tree.get_children():
                selected_tree.delete(item)
            for it in items_list:
                selected_tree.insert("", "end", values=(
                    it["name"], it["quantity"], f"{it['price']:.0f}", f"{it['price'] * it['quantity']:.0f}"
                ), iid=str(it["menu_item_id"]))
            update_total()

        def add_item_to_order(menu_item_id, name, price, stock):
            # Check if already in list
            for it in items_list:
                if it["menu_item_id"] == menu_item_id:
                    if it["quantity"] >= stock:
                        show_error(t("warning"), t("stock_check_failed", name=name))
                        return
                    it["quantity"] += 1
                    refresh_selected_tree()
                    return
            if stock <= 0:
                show_error(t("warning"), t("stock_check_failed", name=name))
                return
            items_list.append({"menu_item_id": menu_item_id, "name": name, "price": price, "quantity": 1})
            refresh_selected_tree()

        def remove_selected_item():
            sel = selected_tree.selection()
            if not sel:
                return
            item_id = int(sel[0])
            items_list[:] = [it for it in items_list if it["menu_item_id"] != item_id]
            refresh_selected_tree()

        remove_btn.config(command=remove_selected_item)

        def load_menu_items(cat_id):
            current_cat[0] = cat_id
            for widget in menu_items_frame.winfo_children():
                widget.destroy()

            # Update button styles
            for cid, (btn, orig_color) in cat_buttons.items():
                if cid == cat_id:
                    btn.config(bg=COLORS["primary"], relief="sunken")
                else:
                    btn.config(bg=orig_color, relief="flat")

            lang = get_lang()
            name_col = "m.name_en" if lang == "en" else "m.name"
            items = execute_query(
                f"""SELECT m.id, {name_col} as display_name, m.name, m.price,
                           COALESCE(i.quantity, 0) as stock
                   FROM menu m
                   LEFT JOIN inventory i ON m.id = i.menu_item_id
                   WHERE m.category_id = ? AND m.is_available = 1
                   ORDER BY m.name""",
                (cat_id,), fetch=True)

            # Scrollable list
            canvas = tk.Canvas(menu_items_frame, bg=COLORS["bg_card"], highlightthickness=0, height=120)
            scrollbar = ttk.Scrollbar(menu_items_frame, orient="vertical", command=canvas.yview)
            inner = tk.Frame(canvas, bg=COLORS["bg_card"])
            inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.create_window((0, 0), window=inner, anchor="nw")
            canvas.configure(yscrollcommand=scrollbar.set)
            canvas.pack(side="left", fill="both", expand=True)
            scrollbar.pack(side="right", fill="y")

            for idx, item in enumerate(items):
                bg = COLORS["row_even"] if idx % 2 == 0 else COLORS["row_odd"]
                stock = item["stock"]
                display_name = item["display_name"] or item["name"]

                row = tk.Frame(inner, bg=bg)
                row.pack(fill="x", pady=1)

                tk.Label(row, text=display_name, font=FONTS["body"], bg=bg,
                         fg=COLORS["text_dark"], anchor="w", width=16).pack(side="left", padx=4, pady=3)
                tk.Label(row, text=f"{item['price']:.0f}", font=FONTS["small"], bg=bg,
                         fg=COLORS["text_accent"]).pack(side="left", padx=4)

                stock_bg = COLORS["danger"] if stock <= 0 else (COLORS["warning_dark"] if stock <= 5 else COLORS["success"])
                stock_text = t("depleted") if stock <= 0 else str(stock)
                tk.Label(row, text=stock_text, font=FONTS["small_bold"], bg=stock_bg,
                         fg=COLORS["text_light"], padx=4).pack(side="left", padx=4, pady=2)

                add_btn = tk.Button(row, text="+", font=FONTS["body_bold"],
                                     bg=COLORS["success"], fg=COLORS["text_light"],
                                     relief="flat", cursor="hand2", bd=0, padx=6, pady=0,
                                     command=lambda mid=item["id"], n=display_name, p=item["price"], s=stock: add_item_to_order(mid, n, p, s))
                add_btn.pack(side="right", padx=4, pady=2)

        # Create category buttons
        lang = get_lang()
        for idx, cat in enumerate(categories):
            color = cat_colors[idx % len(cat_colors)]
            display_name = cat["name"] if lang == "en" else cat["name_ar"]
            btn = tk.Button(cat_bar, text=display_name, font=FONTS["small_bold"],
                            bg=color, fg=COLORS["text_light"], relief="flat", cursor="hand2",
                            pady=3, bd=0, highlightthickness=0,
                            command=lambda c=cat["id"]: load_menu_items(c))
            btn.pack(side="left", fill="x", expand=True, padx=2)
            cat_buttons[cat["id"]] = (btn, color)

        if categories:
            load_menu_items(categories[0]["id"])

        # Save button
        save_btn = create_styled_button(total_frame, t("save"), lambda: None, color="success", width=14)
        save_btn.pack(side="right", padx=5)

        def save_order():
            save_btn.config(state="disabled")
            if not items_list:
                save_btn.config(state="normal")
                show_error(t("error"), t("no_items_selected"))
                return

            order_type = order_type_var.get()
            note = note_entry.get().strip()
            table_num = int(table_var.get())

            if order_type == "complimentary" and not note:
                save_btn.config(state="normal")
                show_error(t("error"), t("complimentary_note_required"))
                return

            # Get table id
            table_row = execute_query("SELECT id FROM tables_info WHERE table_number=?",
                                      (table_num,), fetchone=True)
            table_id = table_row["id"] if table_row else None

            total_cost = 0 if order_type == "complimentary" else sum(
                it["price"] * it["quantity"] for it in items_list)

            try:
                with get_db() as conn:
                    cursor = conn.cursor()

                    # Check stock for all items first
                    for it in items_list:
                        cursor.execute("SELECT quantity FROM inventory WHERE menu_item_id=?",
                                       (it["menu_item_id"],))
                        inv = cursor.fetchone()
                        if not inv or inv["quantity"] < it["quantity"]:
                            save_btn.config(state="normal")
                            show_error(t("error"), t("stock_check_failed", name=it["name"]))
                            return

                    # Insert order
                    cursor.execute(
                        """INSERT INTO hospitality_orders (table_id, order_type, note, total_cost, recorded_by)
                           VALUES (?, ?, ?, ?, ?)""",
                        (table_id, order_type, note, total_cost, self.user_id))
                    order_id = cursor.lastrowid

                    # Insert items + deduct inventory
                    for it in items_list:
                        subtotal = it["price"] * it["quantity"]
                        cursor.execute(
                            """INSERT INTO hospitality_order_items
                               (hospitality_order_id, menu_item_id, quantity, unit_price, subtotal)
                               VALUES (?, ?, ?, ?, ?)""",
                            (order_id, it["menu_item_id"], it["quantity"], it["price"], subtotal))
                        cursor.execute(
                            "UPDATE inventory SET quantity = quantity - ?, last_updated = datetime('now','localtime') WHERE menu_item_id=?",
                            (it["quantity"], it["menu_item_id"]))

                show_info(t("success"), t("hospitality_order_saved"))
                dialog.destroy()
                self._load_hospitality_orders()
            except Exception as e:
                save_btn.config(state="normal")
                show_error(t("error"), str(e))

        save_btn.config(command=save_order)

    # ==================================================
    #  Tab 2 - Worker Plans (unchanged)
    # ==================================================

    def _build_worker_plans_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("add_plan"), self._show_add_worker_plan,
                             color="accent", width=12, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("log_meal"), self._show_log_worker_meal,
                             color="success", width=12, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self._load_worker_plans,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        self.active_only_var = tk.BooleanVar(value=True)
        tk.Checkbutton(toolbar, text=t("active_only"), variable=self.active_only_var,
                       font=FONTS["small"], bg=COLORS["bg_card"],
                       command=self._load_worker_plans).pack(side="left", padx=8)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "worker", "plan_type", "allocation", "start", "end", "total_cost", "status")
        self.plan_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("worker", "col_worker", 130),
                             ("plan_type", "col_plan_type", 80), ("allocation", "col_allocation", 90),
                             ("start", "col_start", 100), ("end", "col_end", 100),
                             ("total_cost", "col_total_cost", 100), ("status", "col_active", 70)]:
            self.plan_tree.heading(col, text=t(key))
            self.plan_tree.column(col, width=w, anchor="center")

        self.plan_tree.tag_configure("active", background="#d5f5e3")
        self.plan_tree.tag_configure("inactive", background="#fadbd8")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.plan_tree.yview)
        self.plan_tree.configure(yscrollcommand=scrollbar.set)
        self.plan_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _load_worker_plans(self):
        for item in self.plan_tree.get_children():
            self.plan_tree.delete(item)

        currency = t("currency")
        plan_map = {"daily": t("plan_daily"), "weekly": t("plan_weekly"), "monthly": t("plan_monthly")}

        if self.active_only_var.get():
            plans = execute_query("SELECT * FROM worker_meal_plans WHERE is_active=1 ORDER BY created_at DESC", fetch=True)
        else:
            plans = execute_query("SELECT * FROM worker_meal_plans ORDER BY is_active DESC, created_at DESC", fetch=True)

        for plan in plans:
            status_text = t("status_active_emp") if plan["is_active"] else t("status_inactive_emp")
            tag = "active" if plan["is_active"] else "inactive"
            self.plan_tree.insert("", "end", values=(
                plan["id"], plan["worker_name"],
                plan_map.get(plan["plan_type"], plan["plan_type"]),
                f"{plan['daily_allocation']:.0f} {currency}",
                plan["start_date"] or "-", plan["end_date"] or "-",
                f"{plan['total_cost']:.0f} {currency}", status_text
            ), tags=(tag,))

    # ==================================================
    #  Tab 3 - Expense Summary
    # ==================================================

    def _build_expense_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        tk.Label(toolbar, text=t("date_from"), font=FONTS["small"], bg=COLORS["bg_card"]).pack(side="left", padx=3)
        self.from_entry = tk.Entry(toolbar, font=FONTS["small"], width=12, bg=COLORS["bg_input"],
                                    relief="solid", bd=1)
        self.from_entry.pack(side="left", padx=3, ipady=2)
        month_start = datetime.now().replace(day=1).strftime("%Y-%m-%d")
        self.from_entry.insert(0, month_start)

        tk.Label(toolbar, text=t("date_to"), font=FONTS["small"], bg=COLORS["bg_card"]).pack(side="left", padx=3)
        self.to_entry = tk.Entry(toolbar, font=FONTS["small"], width=12, bg=COLORS["bg_input"],
                                  relief="solid", bd=1)
        self.to_entry.pack(side="left", padx=3, ipady=2)
        self.to_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        create_styled_button(toolbar, t("refresh"), self._load_expense_summary,
                             color="accent", width=8, font_key="small_bold").pack(side="left", padx=6)

        # Stat cards
        stats_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        stats_frame.pack(fill="x", padx=10, pady=5)

        currency = t("currency")
        self.guest_cost_card = create_stat_card(stats_frame, t("total_guest_meals"), f"0 {currency}", COLORS["info"])
        self.guest_cost_card.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.worker_cost_card = create_stat_card(stats_frame, t("total_worker_meals"), f"0 {currency}", COLORS["success"])
        self.worker_cost_card.pack(side="left", fill="x", expand=True, padx=5)

        self.total_expense_card = create_stat_card(stats_frame, t("total_expenses"), f"0 {currency}", COLORS["danger"])
        self.total_expense_card.pack(side="left", fill="x", expand=True, padx=(5, 0))

        # Breakdown label
        self.breakdown_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        self.breakdown_frame.pack(fill="both", expand=True, padx=10, pady=5)

    def _load_expense_summary(self):
        currency = t("currency")
        date_from = self.from_entry.get().strip()
        date_to = self.to_entry.get().strip()

        if not date_from or not date_to:
            return

        # Old guest_meals data (backward compat)
        guest_total = execute_query(
            "SELECT COALESCE(SUM(cost), 0) as total FROM guest_meals WHERE meal_date >= ? AND meal_date <= ?",
            (date_from, date_to), fetchone=True)

        # New hospitality_orders (paid)
        hosp_paid = execute_query(
            "SELECT COALESCE(SUM(total_cost), 0) as total FROM hospitality_orders WHERE order_type='paid' AND created_at >= ? AND created_at <= ?",
            (f"{date_from} 00:00:00", f"{date_to} 23:59:59"), fetchone=True)

        # New hospitality_orders (complimentary count)
        hosp_comp = execute_query(
            "SELECT COUNT(*) as cnt FROM hospitality_orders WHERE order_type='complimentary' AND created_at >= ? AND created_at <= ?",
            (f"{date_from} 00:00:00", f"{date_to} 23:59:59"), fetchone=True)

        worker_total = execute_query(
            "SELECT COALESCE(SUM(cost), 0) as total FROM worker_meal_log WHERE meal_date >= ? AND meal_date <= ?",
            (date_from, date_to), fetchone=True)

        g = guest_total["total"] + hosp_paid["total"]
        w = worker_total["total"]

        self.guest_cost_card.value_label.config(text=f"{g:.0f} {currency}")
        self.worker_cost_card.value_label.config(text=f"{w:.0f} {currency}")
        self.total_expense_card.value_label.config(text=f"{g + w:.0f} {currency}")

        # Breakdown
        for widget in self.breakdown_frame.winfo_children():
            widget.destroy()

        # Old guest meals breakdown
        guest_breakdown = execute_query(
            """SELECT meal_type, COUNT(*) as cnt, COALESCE(SUM(cost), 0) as total
               FROM guest_meals WHERE meal_date >= ? AND meal_date <= ?
               GROUP BY meal_type ORDER BY total DESC""",
            (date_from, date_to), fetch=True)

        meal_map = {
            "breakfast": t("meal_breakfast"), "lunch": t("meal_lunch"),
            "dinner": t("meal_dinner"), "snack": t("meal_snack")
        }

        if guest_breakdown:
            tk.Label(self.breakdown_frame, text=t("guest_meals_tab"),
                     font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", padx=5, pady=(5, 0))
            for row in guest_breakdown:
                tk.Label(self.breakdown_frame,
                         text=f"  {meal_map.get(row['meal_type'], row['meal_type'])}: {row['cnt']}x = {row['total']:.0f} {currency}",
                         font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["text_dark"]).pack(anchor="w", padx=5)

        # Hospitality orders breakdown
        if hosp_paid["total"] > 0 or hosp_comp["cnt"] > 0:
            tk.Label(self.breakdown_frame, text=t("total_hospitality"),
                     font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", padx=5, pady=(5, 0))
            if hosp_paid["total"] > 0:
                tk.Label(self.breakdown_frame,
                         text=f"  {t('hospitality_paid')}: {hosp_paid['total']:.0f} {currency}",
                         font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["success"]).pack(anchor="w", padx=5)
            if hosp_comp["cnt"] > 0:
                tk.Label(self.breakdown_frame,
                         text=f"  {t('hospitality_complimentary')}: {hosp_comp['cnt']}x",
                         font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["warning_dark"]).pack(anchor="w", padx=5)

    # ==================================================
    #  Dialogs - Worker Plans
    # ==================================================

    def _show_add_worker_plan(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(t("add_plan"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 400, 400)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("add_plan"), font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("worker_name"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        name_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("plan_type"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        plan_var = tk.StringVar()
        plan_combo = ttk.Combobox(form, textvariable=plan_var, font=FONTS["body"],
                                   state="readonly", width=28)
        plan_map = {"daily": t("plan_daily"), "weekly": t("plan_weekly"), "monthly": t("plan_monthly")}
        plan_combo["values"] = list(plan_map.values())
        plan_combo.set(plan_map["daily"])
        plan_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("daily_allocation"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        alloc_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        alloc_entry.pack(fill="x", pady=4, ipady=4)
        alloc_entry.insert(0, "0")

        tk.Label(form, text=t("start_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        start_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        start_entry.pack(fill="x", pady=4, ipady=4)
        start_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(form, text=t("end_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        end_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        end_entry.pack(fill="x", pady=4, ipady=4)

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            name = name_entry.get().strip()
            alloc_text = alloc_entry.get().strip()
            start_date = start_entry.get().strip()
            end_date = end_entry.get().strip()
            plan_display = plan_var.get()

            valid, msg = validate_not_empty(name=name)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(msg))
                return

            alloc = 0
            if alloc_text:
                valid, result = validate_currency(alloc_text)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return
                alloc = result

            if start_date:
                valid, result = validate_date(start_date)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            if end_date:
                valid, result = validate_date(end_date)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            plan_key = "daily"
            for k, v in plan_map.items():
                if v == plan_display:
                    plan_key = k
                    break

            execute_query(
                """INSERT INTO worker_meal_plans (worker_name, plan_type, daily_allocation, start_date, end_date)
                   VALUES (?, ?, ?, ?, ?)""",
                (name, plan_key, alloc, start_date or None, end_date or None))

            show_info(t("success"), t("plan_added"))
            dialog.destroy()
            self._load_worker_plans()

        save_btn.config(command=save)

    def _show_log_worker_meal(self):
        selected = self.plan_tree.selection()
        if not selected:
            show_error(t("warning"), t("select_plan"))
            return

        plan_id = self.plan_tree.item(selected[0], "values")[0]
        plan = execute_query("SELECT * FROM worker_meal_plans WHERE id=?", (plan_id,), fetchone=True)
        if not plan or not plan["is_active"]:
            show_error(t("warning"), t("select_plan"))
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("log_meal"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 380, 300)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["success"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"{t('log_meal')} - {plan['worker_name']}",
                 font=FONTS["subtitle"], bg=COLORS["success"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("meal_type"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        meal_var = tk.StringVar()
        meal_combo = ttk.Combobox(form, textvariable=meal_var, font=FONTS["body"],
                                   state="readonly", width=28)
        meal_map = {"breakfast": t("meal_breakfast"), "lunch": t("meal_lunch"),
                    "dinner": t("meal_dinner"), "snack": t("meal_snack")}
        meal_combo["values"] = list(meal_map.values())
        meal_combo.set(meal_map["lunch"])
        meal_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("meal_cost"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        cost_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        cost_entry.pack(fill="x", pady=4, ipady=4)
        cost_entry.insert(0, str(plan["daily_allocation"]))

        tk.Label(form, text=t("meal_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        date_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        date_entry.pack(fill="x", pady=4, ipady=4)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            cost_text = cost_entry.get().strip()
            meal_date = date_entry.get().strip()
            meal_display = meal_var.get()

            cost = 0
            if cost_text:
                valid, result = validate_currency(cost_text)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return
                cost = result

            if meal_date:
                valid, result = validate_date(meal_date)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            meal_key = "lunch"
            for k, v in meal_map.items():
                if v == meal_display:
                    meal_key = k
                    break

            execute_query(
                """INSERT INTO worker_meal_log (plan_id, meal_type, cost, meal_date, recorded_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (int(plan_id), meal_key, cost, meal_date or None, self.user_id))

            # Update plan total_cost
            execute_query(
                "UPDATE worker_meal_plans SET total_cost = total_cost + ? WHERE id=?",
                (cost, int(plan_id)))

            show_info(t("success"), t("meal_logged"))
            dialog.destroy()
            self._load_worker_plans()

        save_btn.config(command=save)

    # ==================================================
    #  Refresh
    # ==================================================

    def refresh(self):
        self._load_hospitality_orders()
        self._load_worker_plans()
        self._load_expense_summary()
