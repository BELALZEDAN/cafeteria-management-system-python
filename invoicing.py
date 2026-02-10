"""
==============================================
  Invoicing Module - Supplier Invoice Management
==============================================
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database import execute_query, get_db, validate_not_empty, validate_currency, validate_date
from i18n import t
from ui_utils import (
    COLORS, FONTS, show_error, show_info, ask_confirm,
    create_styled_button, create_stat_card, center_window
)


class InvoicingView:
    """Invoice CRUD with payment recording and status automation."""

    def __init__(self, parent, user_id):
        self.parent = parent
        self.user_id = user_id
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(header, text=t("invoicing_header"),
                 font=FONTS["header"], bg=COLORS["primary"],
                 fg=COLORS["text_light"], pady=12).pack()

        # Toolbar
        toolbar = tk.Frame(self.parent, bg=COLORS["bg_main"])
        toolbar.pack(fill="x", padx=15, pady=8)

        create_styled_button(toolbar, t("new_invoice"), self._show_new_invoice_dialog,
                             color="accent", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("record_payment"), self._show_payment_dialog,
                             color="success", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self.refresh,
                             color="info", width=8, font_key="small_bold").pack(side="left", padx=3)

        # Filter
        self.filter_var = tk.StringVar(value="all")
        for val, label_key in [("all", "filter_all"), ("unpaid", "status_unpaid"),
                                ("partially_paid", "status_partially_paid"),
                                ("overdue", "status_overdue"), ("fully_paid", "status_fully_paid")]:
            tk.Radiobutton(toolbar, text=t(label_key), variable=self.filter_var, value=val,
                           font=FONTS["small"], bg=COLORS["bg_main"],
                           command=self.refresh).pack(side="left", padx=4)

        # Stat cards
        stats_frame = tk.Frame(self.parent, bg=COLORS["bg_main"])
        stats_frame.pack(fill="x", padx=15, pady=5)

        currency = t("currency")
        self.debt_card = create_stat_card(stats_frame, t("inv_total_debt"), f"0 {currency}", COLORS["danger"])
        self.debt_card.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.paid_card = create_stat_card(stats_frame, t("inv_paid_month"), f"0 {currency}", COLORS["success"])
        self.paid_card.pack(side="left", fill="x", expand=True, padx=5)

        self.overdue_card = create_stat_card(stats_frame, t("inv_overdue_count"), "0", COLORS["warning_dark"])
        self.overdue_card.pack(side="left", fill="x", expand=True, padx=(5, 0))

        # Invoice treeview
        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 5))

        columns = ("id", "trader", "category", "total", "paid", "balance", "due_date", "status")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("trader", "col_trader", 120),
                             ("category", "col_goods_cat", 100), ("total", "col_total", 90),
                             ("paid", "col_paid", 90), ("balance", "col_balance", 90),
                             ("due_date", "col_due_date", 100), ("status", "col_status", 100)]:
            self.tree.heading(col, text=t(key))
            self.tree.column(col, width=w, anchor="center")

        self.tree.tag_configure("fully_paid", background="#d5f5e3")
        self.tree.tag_configure("partially_paid", background="#fdebd0")
        self.tree.tag_configure("overdue", background="#fadbd8")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<<TreeviewSelect>>", self._on_invoice_select)

        # Detail panel
        self.detail_frame = tk.Frame(self.parent, bg=COLORS["bg_card"],
                                     highlightbackground=COLORS["border_light"], highlightthickness=1)
        self.detail_frame.pack(fill="x", padx=15, pady=(0, 15))

        tk.Label(self.detail_frame, text=t("select_invoice"),
                 font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]).pack(pady=10)

    def refresh(self):
        self._check_overdue_invoices()
        self._load_invoices()
        self._load_stats()

    def _load_invoices(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        currency = t("currency")
        status_filter = self.filter_var.get()

        if status_filter == "all":
            invoices = execute_query(
                "SELECT * FROM invoices ORDER BY created_at DESC", fetch=True)
        else:
            invoices = execute_query(
                "SELECT * FROM invoices WHERE status=? ORDER BY created_at DESC",
                (status_filter,), fetch=True)

        status_map = {
            "unpaid": t("status_unpaid"), "partially_paid": t("status_partially_paid"),
            "fully_paid": t("status_fully_paid"), "overdue": t("status_overdue")
        }

        for inv in invoices:
            tag = inv["status"] if inv["status"] in ("fully_paid", "partially_paid", "overdue") else ""
            self.tree.insert("", "end", values=(
                inv["id"], inv["trader_name"], inv["goods_category"],
                f"{inv['total_amount']:.0f} {currency}", f"{inv['amount_paid']:.0f} {currency}",
                f"{inv['balance_due']:.0f} {currency}", inv["due_date"] or "-",
                status_map.get(inv["status"], inv["status"])
            ), tags=(tag,))

    def _load_stats(self):
        currency = t("currency")

        debt = execute_query(
            "SELECT COALESCE(SUM(balance_due), 0) as total FROM invoices WHERE status != 'fully_paid'",
            fetchone=True)
        self.debt_card.value_label.config(text=f"{debt['total']:.0f} {currency}")

        today = datetime.now()
        month_start = today.replace(day=1).strftime("%Y-%m-%d")
        paid = execute_query(
            "SELECT COALESCE(SUM(amount), 0) as total FROM invoice_payments WHERE payment_date >= ?",
            (month_start,), fetchone=True)
        self.paid_card.value_label.config(text=f"{paid['total']:.0f} {currency}")

        overdue = execute_query(
            "SELECT COUNT(*) as count FROM invoices WHERE status='overdue'", fetchone=True)
        self.overdue_card.value_label.config(text=str(overdue["count"]))

    def _check_overdue_invoices(self):
        today = datetime.now().strftime("%Y-%m-%d")
        execute_query(
            "UPDATE invoices SET status='overdue' WHERE due_date < ? AND status IN ('unpaid', 'partially_paid')",
            (today,))

    def _show_new_invoice_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(t("new_invoice"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 500, 500)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("new_invoice"), font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        # Trader name
        tk.Label(form, text=t("trader_name"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        trader_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        trader_entry.pack(fill="x", pady=4, ipady=4)

        # Goods category
        tk.Label(form, text=t("goods_category"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        cat_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        cat_entry.pack(fill="x", pady=4, ipady=4)

        # Due date
        tk.Label(form, text=t("due_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        due_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        due_entry.pack(fill="x", pady=4, ipady=4)
        due_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        # Items frame
        tk.Label(form, text=t("invoice_items"), font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", pady=(10, 0))

        items_frame = tk.Frame(form, bg=COLORS["bg_card"])
        items_frame.pack(fill="x", pady=5)

        item_rows = []

        def add_item_row():
            row = tk.Frame(items_frame, bg=COLORS["bg_card"])
            row.pack(fill="x", pady=2)
            desc = tk.Entry(row, font=FONTS["small"], width=20, bg=COLORS["bg_input"], relief="solid", bd=1)
            desc.pack(side="left", padx=2, ipady=2)
            qty = tk.Entry(row, font=FONTS["small"], width=6, bg=COLORS["bg_input"], relief="solid", bd=1)
            qty.pack(side="left", padx=2, ipady=2)
            qty.insert(0, "1")
            cost = tk.Entry(row, font=FONTS["small"], width=10, bg=COLORS["bg_input"], relief="solid", bd=1)
            cost.pack(side="left", padx=2, ipady=2)
            item_rows.append((row, desc, qty, cost))

        add_item_row()

        btn_row = tk.Frame(form, bg=COLORS["bg_card"])
        btn_row.pack(fill="x")
        create_styled_button(btn_row, t("add_row"), add_item_row,
                             color="info", width=8, font_key="small_bold").pack(side="left", padx=2)

        # Notes
        tk.Label(form, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w", pady=(5, 0))
        notes_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        notes_entry.pack(fill="x", pady=4, ipady=4)

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            trader = trader_entry.get().strip()
            category = cat_entry.get().strip()
            due_date = due_entry.get().strip()
            notes = notes_entry.get().strip()

            valid, msg = validate_not_empty(trader=trader)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(msg))
                return

            if due_date:
                valid, result = validate_date(due_date)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            # Collect items
            items = []
            total = 0
            for _, desc_e, qty_e, cost_e in item_rows:
                desc = desc_e.get().strip()
                if not desc:
                    continue
                try:
                    q = float(qty_e.get() or "1")
                    c = float(cost_e.get() or "0")
                except ValueError:
                    save_btn.config(state="normal")
                    show_error(t("error"), t("currency_invalid"))
                    return
                sub = q * c
                items.append((desc, q, c, sub))
                total += sub

            if not items:
                save_btn.config(state="normal")
                show_error(t("error"), t("fill_all_fields"))
                return

            try:
                with get_db() as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """INSERT INTO invoices (trader_name, goods_category, total_amount,
                           amount_paid, balance_due, due_date, notes, created_by)
                           VALUES (?, ?, ?, 0, ?, ?, ?, ?)""",
                        (trader, category, total, total, due_date or None, notes, self.user_id))
                    inv_id = cursor.lastrowid

                    for desc, q, c, sub in items:
                        cursor.execute(
                            """INSERT INTO invoice_items (invoice_id, description, quantity, unit_cost, subtotal)
                               VALUES (?, ?, ?, ?, ?)""", (inv_id, desc, q, c, sub))

                show_info(t("success"), t("invoice_saved"))
                dialog.destroy()
                self.refresh()
            except Exception as e:
                save_btn.config(state="normal")
                show_error(t("error"), str(e))

        save_btn.config(command=save)

    def _show_payment_dialog(self):
        selected = self.tree.selection()
        if not selected:
            show_error(t("warning"), t("select_invoice"))
            return

        inv_id = self.tree.item(selected[0], "values")[0]
        invoice = execute_query("SELECT * FROM invoices WHERE id=?", (inv_id,), fetchone=True)
        if not invoice or invoice["status"] == "fully_paid":
            show_error(t("warning"), t("select_invoice"))
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("record_payment"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 380, 280)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["success"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"{t('record_payment')} - #{inv_id}",
                 font=FONTS["subtitle"], bg=COLORS["success"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        currency = t("currency")
        tk.Label(form, text=f"{t('balance_due')}: {invoice['balance_due']:.0f} {currency}",
                 font=FONTS["body_bold"], bg=COLORS["bg_card"], fg=COLORS["danger"]).pack(pady=5)

        tk.Label(form, text=t("payment_amount"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        amount_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        amount_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        notes_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        notes_entry.pack(fill="x", pady=4, ipady=4)

        record_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        record_btn.pack(pady=10)

        def record():
            record_btn.config(state="disabled")
            valid, amount = validate_currency(amount_entry.get())
            if not valid or amount <= 0:
                record_btn.config(state="normal")
                show_error(t("error"), t("currency_invalid"))
                return

            notes = notes_entry.get().strip()
            self._record_payment(int(inv_id), amount, notes)
            dialog.destroy()

        record_btn.config(command=record)

    def _record_payment(self, invoice_id, amount, notes):
        try:
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "INSERT INTO invoice_payments (invoice_id, amount, notes, recorded_by) VALUES (?, ?, ?, ?)",
                    (invoice_id, amount, notes, self.user_id))

                cursor.execute("SELECT total_amount, amount_paid FROM invoices WHERE id=?", (invoice_id,))
                inv = cursor.fetchone()
                new_paid = inv["amount_paid"] + amount
                new_balance = inv["total_amount"] - new_paid

                if new_balance <= 0:
                    new_balance = 0
                    status = "fully_paid"
                else:
                    status = "partially_paid"

                cursor.execute(
                    "UPDATE invoices SET amount_paid=?, balance_due=?, status=?, updated_at=datetime('now','localtime') WHERE id=?",
                    (new_paid, new_balance, status, invoice_id))

            show_info(t("success"), t("payment_recorded"))
            self.refresh()
        except Exception as e:
            show_error(t("error"), str(e))

    def _on_invoice_select(self, event):
        for widget in self.detail_frame.winfo_children():
            widget.destroy()

        selected = self.tree.selection()
        if not selected:
            return

        inv_id = self.tree.item(selected[0], "values")[0]

        # Items
        items = execute_query(
            "SELECT * FROM invoice_items WHERE invoice_id=?", (inv_id,), fetch=True)

        currency = t("currency")
        if items:
            tk.Label(self.detail_frame, text=t("invoice_items"),
                     font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", padx=10, pady=(5, 0))
            for item in items:
                tk.Label(self.detail_frame,
                         text=f"  {item['description']} - {item['quantity']}x @ {item['unit_cost']:.0f} = {item['subtotal']:.0f} {currency}",
                         font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["text_dark"]).pack(anchor="w", padx=10)

        # Payments
        payments = execute_query(
            "SELECT * FROM invoice_payments WHERE invoice_id=? ORDER BY payment_date DESC",
            (inv_id,), fetch=True)

        if payments:
            tk.Label(self.detail_frame, text=t("payment_history"),
                     font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", padx=10, pady=(5, 0))
            for pay in payments:
                tk.Label(self.detail_frame,
                         text=f"  {pay['payment_date']} - {pay['amount']:.0f} {currency} {pay['notes'] or ''}",
                         font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["success"]).pack(anchor="w", padx=10)

        if not items and not payments:
            tk.Label(self.detail_frame, text=t("no_invoices"),
                     font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]).pack(pady=10)
