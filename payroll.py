"""
==============================================
  Payroll Module - Employee, Salary & Advances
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


class PayrollView:
    """Employee management, salary payments, and advance tracking."""

    def __init__(self, parent, user_id):
        self.parent = parent
        self.user_id = user_id
        self._selected_employee_id = None
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(header, text=t("payroll_header"),
                 font=FONTS["header"], bg=COLORS["primary"],
                 fg=COLORS["text_light"], pady=12).pack()

        # Stat cards
        stats_frame = tk.Frame(self.parent, bg=COLORS["bg_main"])
        stats_frame.pack(fill="x", padx=15, pady=5)

        currency = t("currency")
        self.active_card = create_stat_card(stats_frame, t("active_employees"), "0", COLORS["info"])
        self.active_card.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.paid_card = create_stat_card(stats_frame, t("total_paid_month"), f"0 {currency}", COLORS["success"])
        self.paid_card.pack(side="left", fill="x", expand=True, padx=5)

        self.liability_card = create_stat_card(stats_frame, t("payroll_liability"), f"0 {currency}", COLORS["danger"])
        self.liability_card.pack(side="left", fill="x", expand=True, padx=5)

        self.advances_card = create_stat_card(stats_frame, t("undeducted_advances"), f"0 {currency}", COLORS["warning_dark"])
        self.advances_card.pack(side="left", fill="x", expand=True, padx=(5, 0))

        # Notebook tabs
        notebook = ttk.Notebook(self.parent)
        notebook.pack(fill="both", expand=True, padx=15, pady=(5, 0))

        emp_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        pay_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        adv_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        notebook.add(emp_tab, text=f"  {t('employees_tab')}  ")
        notebook.add(pay_tab, text=f"  {t('payments_tab')}  ")
        notebook.add(adv_tab, text=f"  {t('advances_tab')}  ")

        self._build_employees_tab(emp_tab)
        self._build_payments_tab(pay_tab)
        self._build_advances_tab(adv_tab)

        # Employee detail panel below notebook
        self._build_employee_detail_panel()

    def _build_employees_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("add_employee"), self._show_add_employee,
                             color="accent", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("edit_employee"), self._show_edit_employee,
                             color="info", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("toggle_active"), self._toggle_employee_active,
                             color="warning", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self.refresh,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "name", "role", "salary", "cycle", "status")
        self.emp_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("name", "col_name", 150),
                             ("role", "employee_role", 120), ("salary", "col_salary", 100),
                             ("cycle", "col_cycle", 80), ("status", "col_active", 80)]:
            self.emp_tree.heading(col, text=t(key))
            self.emp_tree.column(col, width=w, anchor="center")

        self.emp_tree.tag_configure("active", background="#d5f5e3")
        self.emp_tree.tag_configure("inactive", background="#fadbd8")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.emp_tree.yview)
        self.emp_tree.configure(yscrollcommand=scrollbar.set)
        self.emp_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.emp_tree.bind("<<TreeviewSelect>>", self._on_employee_select)

    def _build_payments_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("record_salary"), self._show_record_salary,
                             color="success", width=16, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self.refresh,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "employee", "amount", "type", "period", "date", "notes")
        self.pay_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("employee", "col_employee", 130),
                             ("amount", "col_amount", 90), ("type", "col_type", 70),
                             ("period", "col_period", 150), ("date", "col_payment_date", 110),
                             ("notes", "col_notes", 120)]:
            self.pay_tree.heading(col, text=t(key))
            self.pay_tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.pay_tree.yview)
        self.pay_tree.configure(yscrollcommand=scrollbar.set)
        self.pay_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_advances_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("record_advance"), self._show_record_advance,
                             color="accent", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self.refresh,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        tk.Label(toolbar, text=t("auto_deduction_info"), font=FONTS["small"],
                 bg=COLORS["bg_card"], fg=COLORS["text_muted"]).pack(side="right", padx=10)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "employee", "amount", "date", "status", "notes")
        self.adv_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=10, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("employee", "col_employee", 140),
                             ("amount", "col_amount", 100), ("date", "col_advance_date", 120),
                             ("status", "col_is_deducted", 100), ("notes", "col_notes", 150)]:
            self.adv_tree.heading(col, text=t(key))
            self.adv_tree.column(col, width=w, anchor="center")

        self.adv_tree.tag_configure("deducted", background="#d5f5e3")
        self.adv_tree.tag_configure("not_deducted", background="#fdebd0")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.adv_tree.yview)
        self.adv_tree.configure(yscrollcommand=scrollbar.set)
        self.adv_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def _build_employee_detail_panel(self):
        self.detail_frame = tk.Frame(self.parent, bg=COLORS["bg_card"],
                                     highlightbackground=COLORS["border_light"], highlightthickness=1)
        self.detail_frame.pack(fill="x", padx=15, pady=(5, 15))

        tk.Label(self.detail_frame, text=t("select_employee_detail"),
                 font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]).pack(pady=10)

    def refresh(self):
        self._load_employees()
        self._load_payments()
        self._load_advances()
        self._load_stats()
        if self._selected_employee_id:
            self._load_employee_detail(self._selected_employee_id)

    def _load_employees(self):
        for item in self.emp_tree.get_children():
            self.emp_tree.delete(item)

        currency = t("currency")
        cycle_map = {"daily": t("cycle_daily"), "weekly": t("cycle_weekly"), "monthly": t("cycle_monthly")}

        employees = execute_query("SELECT * FROM employees ORDER BY is_active DESC, name", fetch=True)
        for emp in employees:
            status_text = t("status_active_emp") if emp["is_active"] else t("status_inactive_emp")
            tag = "active" if emp["is_active"] else "inactive"
            self.emp_tree.insert("", "end", values=(
                emp["id"], emp["name"], emp["role"],
                f"{emp['base_salary']:.0f} {currency}",
                cycle_map.get(emp["payment_cycle"], emp["payment_cycle"]),
                status_text
            ), tags=(tag,))

    def _load_payments(self):
        for item in self.pay_tree.get_children():
            self.pay_tree.delete(item)

        currency = t("currency")
        type_map = {"full": t("payment_full"), "partial": t("payment_partial"), "advance": t("payment_advance")}

        payments = execute_query(
            """SELECT sp.*, e.name as emp_name
               FROM salary_payments sp
               JOIN employees e ON sp.employee_id = e.id
               ORDER BY sp.payment_date DESC""", fetch=True)

        for pay in payments:
            period = ""
            if pay["period_start"] and pay["period_end"]:
                period = f"{pay['period_start']} → {pay['period_end']}"
            ptype = type_map.get(pay["payment_type"] or "full", t("payment_full"))
            self.pay_tree.insert("", "end", values=(
                pay["id"], pay["emp_name"], f"{pay['amount']:.0f} {currency}",
                ptype, period, pay["payment_date"] or "-", pay["notes"] or ""
            ))

    def _load_advances(self):
        for item in self.adv_tree.get_children():
            self.adv_tree.delete(item)

        currency = t("currency")
        advances = execute_query(
            """SELECT ea.*, e.name as emp_name
               FROM employee_advances ea
               JOIN employees e ON ea.employee_id = e.id
               ORDER BY ea.advance_date DESC""", fetch=True)

        for adv in advances:
            status_text = t("deducted") if adv["is_deducted"] else t("not_deducted")
            tag = "deducted" if adv["is_deducted"] else "not_deducted"
            self.adv_tree.insert("", "end", values=(
                adv["id"], adv["emp_name"], f"{adv['amount']:.0f} {currency}",
                adv["advance_date"] or "-", status_text, adv["notes"] or ""
            ), tags=(tag,))

    def _load_stats(self):
        currency = t("currency")

        active = execute_query("SELECT COUNT(*) as c FROM employees WHERE is_active=1", fetchone=True)
        self.active_card.value_label.config(text=str(active["c"]))

        today = datetime.now()
        month_start = today.replace(day=1).strftime("%Y-%m-%d")
        paid = execute_query(
            "SELECT COALESCE(SUM(amount), 0) as total FROM salary_payments WHERE payment_date >= ?",
            (month_start,), fetchone=True)
        self.paid_card.value_label.config(text=f"{paid['total']:.0f} {currency}")

        liability = execute_query(
            "SELECT COALESCE(SUM(base_salary), 0) as total FROM employees WHERE is_active=1",
            fetchone=True)
        self.liability_card.value_label.config(text=f"{liability['total']:.0f} {currency}")

        undeducted = execute_query(
            "SELECT COALESCE(SUM(amount), 0) as total FROM employee_advances WHERE is_deducted=0",
            fetchone=True)
        self.advances_card.value_label.config(text=f"{undeducted['total']:.0f} {currency}")

    def _on_employee_select(self, event):
        selected = self.emp_tree.selection()
        if not selected:
            return
        emp_id = self.emp_tree.item(selected[0], "values")[0]
        self._selected_employee_id = int(emp_id)
        self._load_employee_detail(int(emp_id))

    def _load_employee_detail(self, employee_id):
        for widget in self.detail_frame.winfo_children():
            widget.destroy()

        currency = t("currency")
        emp = execute_query("SELECT * FROM employees WHERE id=?", (employee_id,), fetchone=True)
        if not emp:
            return

        # Header
        header_f = tk.Frame(self.detail_frame, bg=COLORS["info"], height=36)
        header_f.pack(fill="x")
        header_f.pack_propagate(False)
        tk.Label(header_f, text=f"{t('employee_detail')}: {emp['name']}",
                 font=FONTS["body_bold"], bg=COLORS["info"], fg=COLORS["text_light"]).pack(expand=True)

        content = tk.Frame(self.detail_frame, bg=COLORS["bg_card"])
        content.pack(fill="x", padx=10, pady=8)

        # Breakdown
        base = emp["base_salary"]
        undeducted = execute_query(
            "SELECT COALESCE(SUM(amount), 0) as total FROM employee_advances WHERE employee_id=? AND is_deducted=0",
            (employee_id,), fetchone=True)
        total_adv = undeducted["total"]
        net = base - total_adv

        left = tk.Frame(content, bg=COLORS["bg_card"])
        left.pack(side="left", fill="x", expand=True)

        tk.Label(left, text=f"{t('base_salary_label')}: {base:.0f} {currency}",
                 font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_dark"]).pack(anchor="w")
        tk.Label(left, text=f"{t('total_deductions')}: -{total_adv:.0f} {currency}",
                 font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["danger"]).pack(anchor="w")
        tk.Label(left, text=f"{t('net_payable')}: {net:.0f} {currency}",
                 font=FONTS["body_bold"], bg=COLORS["bg_card"], fg=COLORS["success"]).pack(anchor="w", pady=(4, 0))

        # Transaction history
        right = tk.Frame(content, bg=COLORS["bg_card"])
        right.pack(side="right", fill="x", expand=True)

        tk.Label(right, text=t("transaction_history"),
                 font=FONTS["body_bold"], bg=COLORS["bg_card"], fg=COLORS["text_dark"]).pack(anchor="w")

        # Recent payments
        payments = execute_query(
            "SELECT amount, payment_date, payment_type FROM salary_payments WHERE employee_id=? ORDER BY payment_date DESC LIMIT 5",
            (employee_id,), fetch=True)
        type_map = {"full": t("payment_full"), "partial": t("payment_partial"), "advance": t("payment_advance")}
        for p in payments:
            ptype = type_map.get(p["payment_type"] or "full", t("payment_full"))
            tk.Label(right,
                     text=f"  {p['payment_date'] or '-'}: {p['amount']:.0f} {currency} ({ptype})",
                     font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["success"]).pack(anchor="w")

        # Recent advances
        advances = execute_query(
            "SELECT amount, advance_date, is_deducted FROM employee_advances WHERE employee_id=? ORDER BY advance_date DESC LIMIT 5",
            (employee_id,), fetch=True)
        for a in advances:
            status = t("deducted") if a["is_deducted"] else t("not_deducted")
            tk.Label(right,
                     text=f"  {a['advance_date'] or '-'}: -{a['amount']:.0f} {currency} ({status})",
                     font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["warning_dark"]).pack(anchor="w")

    def _show_add_employee(self):
        self._show_employee_dialog(t("add_employee"))

    def _show_edit_employee(self):
        selected = self.emp_tree.selection()
        if not selected:
            show_error(t("warning"), t("select_employee"))
            return
        emp_id = self.emp_tree.item(selected[0], "values")[0]
        emp = execute_query("SELECT * FROM employees WHERE id=?", (emp_id,), fetchone=True)
        if emp:
            self._show_employee_dialog(t("edit_employee"), emp)

    def _show_employee_dialog(self, title, emp=None):
        dialog = tk.Toplevel(self.parent)
        dialog.title(title)
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 400, 380)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=title, font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("employee_name"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        name_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("employee_role"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        role_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        role_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("base_salary"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        salary_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        salary_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("payment_cycle"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        cycle_var = tk.StringVar(value="monthly")
        cycle_combo = ttk.Combobox(form, textvariable=cycle_var, font=FONTS["body"],
                                    state="readonly", width=28)
        cycle_map = {"daily": t("cycle_daily"), "weekly": t("cycle_weekly"), "monthly": t("cycle_monthly")}
        cycle_combo["values"] = list(cycle_map.values())
        cycle_combo.set(cycle_map["monthly"])
        cycle_combo.pack(fill="x", pady=4)

        if emp:
            name_entry.insert(0, emp["name"])
            role_entry.insert(0, emp["role"] or "")
            salary_entry.insert(0, str(emp["base_salary"]))
            if emp["payment_cycle"] in cycle_map:
                cycle_combo.set(cycle_map[emp["payment_cycle"]])

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            name = name_entry.get().strip()
            role = role_entry.get().strip()
            salary_text = salary_entry.get().strip()
            cycle_display = cycle_var.get()

            valid, msg = validate_not_empty(name=name, salary=salary_text)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(msg))
                return

            valid, salary = validate_currency(salary_text)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(salary))
                return

            cycle_key = "monthly"
            for k, v in cycle_map.items():
                if v == cycle_display:
                    cycle_key = k
                    break

            if emp:
                execute_query(
                    "UPDATE employees SET name=?, role=?, base_salary=?, payment_cycle=? WHERE id=?",
                    (name, role, salary, cycle_key, emp["id"]))
                show_info(t("success"), t("employee_updated"))
            else:
                execute_query(
                    "INSERT INTO employees (name, role, base_salary, payment_cycle) VALUES (?, ?, ?, ?)",
                    (name, role, salary, cycle_key))
                show_info(t("success"), t("employee_added"))

            dialog.destroy()
            self.refresh()

        save_btn.config(command=save)

    def _toggle_employee_active(self):
        selected = self.emp_tree.selection()
        if not selected:
            show_error(t("warning"), t("select_employee"))
            return

        emp_id = self.emp_tree.item(selected[0], "values")[0]
        execute_query("UPDATE employees SET is_active = CASE WHEN is_active=1 THEN 0 ELSE 1 END WHERE id=?",
                      (int(emp_id),))
        self.refresh()

    def _show_record_advance(self):
        employees = execute_query("SELECT * FROM employees WHERE is_active=1 ORDER BY name", fetch=True)
        if not employees:
            show_error(t("warning"), t("select_employee"))
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("record_advance"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 400, 350)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["warning_dark"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("record_advance"), font=FONTS["subtitle"],
                 bg=COLORS["warning_dark"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("select_employee"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        emp_var = tk.StringVar()
        emp_combo = ttk.Combobox(form, textvariable=emp_var, font=FONTS["body"], state="readonly", width=30)
        emp_names = {emp["id"]: emp["name"] for emp in employees}
        emp_combo["values"] = list(emp_names.values())
        emp_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("advance_amount"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        amount_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        amount_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("advance_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        date_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        date_entry.pack(fill="x", pady=4, ipady=4)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(form, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        notes_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        notes_entry.pack(fill="x", pady=4, ipady=4)

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            selected_name = emp_var.get()
            if not selected_name:
                save_btn.config(state="normal")
                show_error(t("error"), t("select_employee"))
                return

            valid, amount = validate_currency(amount_entry.get())
            if not valid or amount <= 0:
                save_btn.config(state="normal")
                show_error(t("error"), t("currency_invalid"))
                return

            adv_date = date_entry.get().strip()
            if adv_date:
                valid, result = validate_date(adv_date)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            notes = notes_entry.get().strip()

            emp_id = None
            for eid, ename in emp_names.items():
                if ename == selected_name:
                    emp_id = eid
                    break

            execute_query(
                """INSERT INTO employee_advances (employee_id, amount, advance_date, notes, recorded_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (emp_id, amount, adv_date or None, notes, self.user_id))

            show_info(t("success"), t("advance_recorded"))
            dialog.destroy()
            self.refresh()

        save_btn.config(command=save)

    def _show_record_salary(self):
        employees = execute_query("SELECT * FROM employees WHERE is_active=1 ORDER BY name", fetch=True)
        if not employees:
            show_error(t("warning"), t("select_employee"))
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("record_salary"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 420, 450)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["success"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("record_salary"), font=FONTS["subtitle"],
                 bg=COLORS["success"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("select_employee"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        emp_var = tk.StringVar()
        emp_combo = ttk.Combobox(form, textvariable=emp_var, font=FONTS["body"], state="readonly", width=30)
        emp_names = {emp["id"]: f"{emp['name']} ({emp['base_salary']:.0f})" for emp in employees}
        emp_combo["values"] = list(emp_names.values())
        emp_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("payment_amount"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        amount_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        amount_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("payment_type"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        ptype_var = tk.StringVar()
        ptype_combo = ttk.Combobox(form, textvariable=ptype_var, font=FONTS["body"], state="readonly", width=30)
        ptype_map = {"full": t("payment_full"), "partial": t("payment_partial")}
        ptype_combo["values"] = list(ptype_map.values())
        ptype_combo.set(ptype_map["full"])
        ptype_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("period_start"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        start_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        start_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("period_end"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        end_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        end_entry.pack(fill="x", pady=4, ipady=4)
        end_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(form, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        notes_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        notes_entry.pack(fill="x", pady=4, ipady=4)

        def on_emp_select(event):
            selected_name = emp_var.get()
            for eid, ename in emp_names.items():
                if ename == selected_name:
                    emp = execute_query("SELECT * FROM employees WHERE id=?", (eid,), fetchone=True)
                    if emp:
                        amount_entry.delete(0, tk.END)
                        amount_entry.insert(0, str(emp["base_salary"]))
                    break

        emp_combo.bind("<<ComboboxSelected>>", on_emp_select)

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            selected_name = emp_var.get()
            if not selected_name:
                save_btn.config(state="normal")
                show_error(t("error"), t("select_employee"))
                return

            valid, amount = validate_currency(amount_entry.get())
            if not valid or amount <= 0:
                save_btn.config(state="normal")
                show_error(t("error"), t("currency_invalid"))
                return

            period_start = start_entry.get().strip()
            period_end = end_entry.get().strip()
            notes = notes_entry.get().strip()

            if period_start:
                valid, result = validate_date(period_start)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            if period_end:
                valid, result = validate_date(period_end)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return

            # Resolve payment type
            ptype_display = ptype_var.get()
            ptype_key = "full"
            for k, v in ptype_map.items():
                if v == ptype_display:
                    ptype_key = k
                    break

            emp_id = None
            for eid, ename in emp_names.items():
                if ename == selected_name:
                    emp_id = eid
                    break

            # Check for undeducted advances
            advances = execute_query(
                "SELECT * FROM employee_advances WHERE employee_id=? AND is_deducted=0 ORDER BY advance_date",
                (emp_id,), fetch=True)

            if advances:
                total_adv = sum(a["amount"] for a in advances)
                net_payment = amount - total_adv

                # Build breakdown message
                breakdown = f"{t('base_salary_label')}: {amount:.0f}\n"
                for a in advances:
                    breakdown += f"− {t('advance_salfa')} #{a['id']} ({a['advance_date'] or '-'}): {a['amount']:.0f}\n"
                breakdown += f"= {t('net_payable')}: {net_payment:.0f}"

                if not ask_confirm(t("deduction_breakdown"), breakdown):
                    save_btn.config(state="normal")
                    return

                # Atomic transaction: insert payment + deduct advances
                try:
                    with get_db() as conn:
                        cursor = conn.cursor()
                        cursor.execute(
                            """INSERT INTO salary_payments
                               (employee_id, amount, period_start, period_end, payment_type, notes, recorded_by)
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (emp_id, amount, period_start or None, period_end or None,
                             ptype_key, notes, self.user_id))
                        payment_id = cursor.lastrowid

                        cursor.execute(
                            """UPDATE employee_advances
                               SET is_deducted=1, deducted_from_payment_id=?
                               WHERE employee_id=? AND is_deducted=0""",
                            (payment_id, emp_id))

                    show_info(t("success"), t("salary_recorded"))
                    dialog.destroy()
                    self.refresh()
                except Exception as e:
                    save_btn.config(state="normal")
                    show_error(t("error"), str(e))
            else:
                # No advances, simple insert
                execute_query(
                    """INSERT INTO salary_payments
                       (employee_id, amount, period_start, period_end, payment_type, notes, recorded_by)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (emp_id, amount, period_start or None, period_end or None,
                     ptype_key, notes, self.user_id))

                show_info(t("success"), t("salary_recorded"))
                dialog.destroy()
                self.refresh()

        save_btn.config(command=save)
