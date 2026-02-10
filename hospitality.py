"""
==============================================
  Hospitality Module - Guest & Worker Meals
==============================================
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
from database import execute_query, validate_not_empty, validate_currency, validate_date
from i18n import t
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    create_styled_button, create_stat_card, center_window
)


class HospitalityView:
    """Guest meals, worker meal plans, and expense tracking."""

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

        guest_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        worker_tab = tk.Frame(notebook, bg=COLORS["bg_card"])
        expense_tab = tk.Frame(notebook, bg=COLORS["bg_card"])

        notebook.add(guest_tab, text=f"  {t('guest_meals_tab')}  ")
        notebook.add(worker_tab, text=f"  {t('worker_plans_tab')}  ")
        notebook.add(expense_tab, text=f"  {t('expense_tab')}  ")

        self._build_guest_meals_tab(guest_tab)
        self._build_worker_plans_tab(worker_tab)
        self._build_expense_tab(expense_tab)

    def _build_guest_meals_tab(self, parent):
        toolbar = tk.Frame(parent, bg=COLORS["bg_card"])
        toolbar.pack(fill="x", padx=10, pady=8)

        create_styled_button(toolbar, t("add_guest_meal"), self._show_add_guest_meal,
                             color="accent", width=16, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self._load_guest_meals,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        tree_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        columns = ("id", "guest", "meal_type", "cost", "date", "notes")
        self.guest_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=12, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("guest", "col_guest", 150),
                             ("meal_type", "col_meal_type", 100), ("cost", "col_cost", 90),
                             ("date", "col_meal_date", 120), ("notes", "col_notes", 150)]:
            self.guest_tree.heading(col, text=t(key))
            self.guest_tree.column(col, width=w, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.guest_tree.yview)
        self.guest_tree.configure(yscrollcommand=scrollbar.set)
        self.guest_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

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

    def refresh(self):
        self._load_guest_meals()
        self._load_worker_plans()
        self._load_expense_summary()

    def _load_guest_meals(self):
        for item in self.guest_tree.get_children():
            self.guest_tree.delete(item)

        currency = t("currency")
        meal_map = {
            "breakfast": t("meal_breakfast"), "lunch": t("meal_lunch"),
            "dinner": t("meal_dinner"), "snack": t("meal_snack")
        }

        meals = execute_query(
            "SELECT * FROM guest_meals ORDER BY meal_date DESC, created_at DESC", fetch=True)

        for meal in meals:
            self.guest_tree.insert("", "end", values=(
                meal["id"], meal["guest_name"],
                meal_map.get(meal["meal_type"], meal["meal_type"]),
                f"{meal['cost']:.0f} {currency}",
                meal["meal_date"] or "-", meal["notes"] or ""
            ))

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

    def _load_expense_summary(self):
        currency = t("currency")
        date_from = self.from_entry.get().strip()
        date_to = self.to_entry.get().strip()

        if not date_from or not date_to:
            return

        guest_total = execute_query(
            "SELECT COALESCE(SUM(cost), 0) as total FROM guest_meals WHERE meal_date >= ? AND meal_date <= ?",
            (date_from, date_to), fetchone=True)

        worker_total = execute_query(
            "SELECT COALESCE(SUM(cost), 0) as total FROM worker_meal_log WHERE meal_date >= ? AND meal_date <= ?",
            (date_from, date_to), fetchone=True)

        g = guest_total["total"]
        w = worker_total["total"]

        self.guest_cost_card.value_label.config(text=f"{g:.0f} {currency}")
        self.worker_cost_card.value_label.config(text=f"{w:.0f} {currency}")
        self.total_expense_card.value_label.config(text=f"{g + w:.0f} {currency}")

        # Breakdown
        for widget in self.breakdown_frame.winfo_children():
            widget.destroy()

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

    def _show_add_guest_meal(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(t("add_guest_meal"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 400, 380)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("add_guest_meal"), font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("guest_name"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        name_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(fill="x", pady=4, ipady=4)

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
        cost_entry.insert(0, "0")

        tk.Label(form, text=t("meal_date"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        date_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        date_entry.pack(fill="x", pady=4, ipady=4)
        date_entry.insert(0, datetime.now().strftime("%Y-%m-%d"))

        tk.Label(form, text=t("notes"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        notes_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        notes_entry.pack(fill="x", pady=4, ipady=4)

        def save():
            name = name_entry.get().strip()
            cost_text = cost_entry.get().strip()
            meal_date = date_entry.get().strip()
            notes = notes_entry.get().strip()
            meal_display = meal_var.get()

            valid, msg = validate_not_empty(name=name)
            if not valid:
                show_error(t("error"), t(msg))
                return

            cost = 0
            if cost_text:
                valid, result = validate_currency(cost_text)
                if not valid:
                    show_error(t("error"), t(result))
                    return
                cost = result

            if meal_date:
                valid, result = validate_date(meal_date)
                if not valid:
                    show_error(t("error"), t(result))
                    return

            meal_key = "lunch"
            for k, v in meal_map.items():
                if v == meal_display:
                    meal_key = k
                    break

            execute_query(
                """INSERT INTO guest_meals (guest_name, meal_type, cost, meal_date, notes, recorded_by)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (name, meal_key, cost, meal_date or None, notes, self.user_id))

            show_info(t("success"), t("meal_added"))
            dialog.destroy()
            self._load_guest_meals()

        create_styled_button(form, t("save"), save, color="success", width=18).pack(pady=10)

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

        def save():
            name = name_entry.get().strip()
            alloc_text = alloc_entry.get().strip()
            start_date = start_entry.get().strip()
            end_date = end_entry.get().strip()
            plan_display = plan_var.get()

            valid, msg = validate_not_empty(name=name)
            if not valid:
                show_error(t("error"), t(msg))
                return

            alloc = 0
            if alloc_text:
                valid, result = validate_currency(alloc_text)
                if not valid:
                    show_error(t("error"), t(result))
                    return
                alloc = result

            if start_date:
                valid, result = validate_date(start_date)
                if not valid:
                    show_error(t("error"), t(result))
                    return

            if end_date:
                valid, result = validate_date(end_date)
                if not valid:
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

        create_styled_button(form, t("save"), save, color="success", width=18).pack(pady=10)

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

        def save():
            cost_text = cost_entry.get().strip()
            meal_date = date_entry.get().strip()
            meal_display = meal_var.get()

            cost = 0
            if cost_text:
                valid, result = validate_currency(cost_text)
                if not valid:
                    show_error(t("error"), t(result))
                    return
                cost = result

            if meal_date:
                valid, result = validate_date(meal_date)
                if not valid:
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

        create_styled_button(form, t("save"), save, color="success", width=18).pack(pady=10)
