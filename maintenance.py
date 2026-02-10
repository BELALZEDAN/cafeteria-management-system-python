"""
==============================================
  Maintenance Module - Ticket Management
==============================================
"""

import tkinter as tk
from tkinter import ttk
from database import execute_query, validate_not_empty, validate_currency
from i18n import t
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    create_styled_button, create_stat_card, center_window
)


class MaintenanceView:
    """Maintenance ticket system with priority and cost tracking."""

    def __init__(self, parent, user_id):
        self.parent = parent
        self.user_id = user_id
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(header, text=t("maintenance_header"),
                 font=FONTS["header"], bg=COLORS["primary"],
                 fg=COLORS["text_light"], pady=12).pack()

        # Toolbar
        toolbar = tk.Frame(self.parent, bg=COLORS["bg_main"])
        toolbar.pack(fill="x", padx=15, pady=8)

        create_styled_button(toolbar, t("new_ticket"), self._show_new_ticket_dialog,
                             color="accent", width=16, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("update_status"), self._show_update_status_dialog,
                             color="info", width=14, font_key="small_bold").pack(side="left", padx=3)
        create_styled_button(toolbar, t("refresh"), self.refresh,
                             color="primary_light", width=8, font_key="small_bold").pack(side="left", padx=3)

        # Filter
        self.filter_var = tk.StringVar(value="all")
        for val, label_key in [("all", "filter_all"), ("open", "status_open"),
                                ("in_progress", "status_in_progress"),
                                ("resolved", "status_resolved"), ("closed", "status_closed")]:
            tk.Radiobutton(toolbar, text=t(label_key), variable=self.filter_var, value=val,
                           font=FONTS["small"], bg=COLORS["bg_main"],
                           command=self.refresh).pack(side="left", padx=4)

        # Stat cards
        stats_frame = tk.Frame(self.parent, bg=COLORS["bg_main"])
        stats_frame.pack(fill="x", padx=15, pady=5)

        currency = t("currency")
        self.total_card = create_stat_card(stats_frame, t("total_tickets"), "0", COLORS["info"])
        self.total_card.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.open_card = create_stat_card(stats_frame, t("open_tickets"), "0", COLORS["warning_dark"])
        self.open_card.pack(side="left", fill="x", expand=True, padx=5)

        self.cost_card = create_stat_card(stats_frame, t("total_cost"), f"0 {currency}", COLORS["success"])
        self.cost_card.pack(side="left", fill="x", expand=True, padx=5)

        self.critical_card = create_stat_card(stats_frame, t("critical_count"), "0", COLORS["danger"])
        self.critical_card.pack(side="left", fill="x", expand=True, padx=(5, 0))

        # Treeview
        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        columns = ("id", "title", "priority", "cost", "status", "created_at", "resolved_at")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=14, selectmode="browse")

        for col, key, w in [("id", "col_id", 40), ("title", "col_title", 200),
                             ("priority", "col_priority", 80), ("cost", "col_cost", 90),
                             ("status", "col_status", 100), ("created_at", "col_created_at", 130),
                             ("resolved_at", "col_resolved_at", 130)]:
            self.tree.heading(col, text=t(key))
            self.tree.column(col, width=w, anchor="center")

        self.tree.tag_configure("critical", background="#fadbd8")
        self.tree.tag_configure("high", background="#fdebd0")
        self.tree.tag_configure("resolved", background="#d5f5e3")
        self.tree.tag_configure("closed", background="#d6dbdf")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def refresh(self):
        self._load_tickets()
        self._load_stats()

    def _load_tickets(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        currency = t("currency")
        status_filter = self.filter_var.get()

        priority_map = {
            "low": t("priority_low"), "medium": t("priority_medium"),
            "high": t("priority_high"), "critical": t("priority_critical")
        }
        status_map = {
            "open": t("status_open"), "in_progress": t("status_in_progress"),
            "resolved": t("status_resolved"), "closed": t("status_closed")
        }

        if status_filter == "all":
            tickets = execute_query(
                "SELECT * FROM maintenance_tickets ORDER BY CASE priority WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, created_at DESC",
                fetch=True)
        else:
            tickets = execute_query(
                "SELECT * FROM maintenance_tickets WHERE status=? ORDER BY CASE priority WHEN 'critical' THEN 0 WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, created_at DESC",
                (status_filter,), fetch=True)

        for ticket in tickets:
            tag = ""
            if ticket["priority"] in ("critical", "high"):
                tag = ticket["priority"]
            elif ticket["status"] in ("resolved", "closed"):
                tag = ticket["status"]

            self.tree.insert("", "end", values=(
                ticket["id"], ticket["title"],
                priority_map.get(ticket["priority"], ticket["priority"]),
                f"{ticket['cost']:.0f} {currency}",
                status_map.get(ticket["status"], ticket["status"]),
                ticket["created_at"] or "-",
                ticket["resolved_at"] or "-"
            ), tags=(tag,))

    def _load_stats(self):
        currency = t("currency")

        total = execute_query("SELECT COUNT(*) as c FROM maintenance_tickets", fetchone=True)
        self.total_card.value_label.config(text=str(total["c"]))

        open_count = execute_query(
            "SELECT COUNT(*) as c FROM maintenance_tickets WHERE status IN ('open', 'in_progress')",
            fetchone=True)
        self.open_card.value_label.config(text=str(open_count["c"]))

        cost = execute_query(
            "SELECT COALESCE(SUM(cost), 0) as total FROM maintenance_tickets",
            fetchone=True)
        self.cost_card.value_label.config(text=f"{cost['total']:.0f} {currency}")

        critical = execute_query(
            "SELECT COUNT(*) as c FROM maintenance_tickets WHERE priority='critical' AND status IN ('open', 'in_progress')",
            fetchone=True)
        self.critical_card.value_label.config(text=str(critical["c"]))

    def _show_new_ticket_dialog(self):
        dialog = tk.Toplevel(self.parent)
        dialog.title(t("new_ticket"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 450, 420)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=t("new_ticket"), font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=t("ticket_title"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        title_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        title_entry.pack(fill="x", pady=4, ipady=4)

        tk.Label(form, text=t("ticket_description"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        desc_text = tk.Text(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1,
                            height=4, width=30)
        desc_text.pack(fill="x", pady=4)

        tk.Label(form, text=t("ticket_priority"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        priority_var = tk.StringVar(value="medium")
        priority_combo = ttk.Combobox(form, textvariable=priority_var, font=FONTS["body"],
                                       state="readonly", width=28)
        priority_map = {"low": t("priority_low"), "medium": t("priority_medium"),
                        "high": t("priority_high"), "critical": t("priority_critical")}
        priority_combo["values"] = list(priority_map.values())
        priority_combo.set(priority_map["medium"])
        priority_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("ticket_cost"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        cost_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        cost_entry.pack(fill="x", pady=4, ipady=4)
        cost_entry.insert(0, "0")

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            title = title_entry.get().strip()
            description = desc_text.get("1.0", tk.END).strip()
            cost_text = cost_entry.get().strip()
            priority_display = priority_var.get()

            valid, msg = validate_not_empty(title=title)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(msg))
                return

            cost = 0
            if cost_text:
                valid, result = validate_currency(cost_text)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return
                cost = result

            priority_key = "medium"
            for k, v in priority_map.items():
                if v == priority_display:
                    priority_key = k
                    break

            execute_query(
                """INSERT INTO maintenance_tickets (title, description, priority, cost, created_by)
                   VALUES (?, ?, ?, ?, ?)""",
                (title, description, priority_key, cost, self.user_id))

            show_info(t("success"), t("ticket_saved"))
            dialog.destroy()
            self.refresh()

        save_btn.config(command=save)

    def _show_update_status_dialog(self):
        selected = self.tree.selection()
        if not selected:
            show_error(t("warning"), t("select_ticket"))
            return

        ticket_id = self.tree.item(selected[0], "values")[0]
        ticket = execute_query("SELECT * FROM maintenance_tickets WHERE id=?", (ticket_id,), fetchone=True)
        if not ticket:
            return

        dialog = tk.Toplevel(self.parent)
        dialog.title(t("update_status"))
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 380, 300)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["info"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"{t('update_status')} - #{ticket_id}",
                 font=FONTS["subtitle"], bg=COLORS["info"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, padx=20, pady=10)

        tk.Label(form, text=f"{t('col_title')}: {ticket['title']}",
                 font=FONTS["body_bold"], bg=COLORS["bg_card"]).pack(anchor="w", pady=5)

        tk.Label(form, text=t("new_status"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        status_var = tk.StringVar()
        status_combo = ttk.Combobox(form, textvariable=status_var, font=FONTS["body"],
                                     state="readonly", width=28)
        status_map = {"open": t("status_open"), "in_progress": t("status_in_progress"),
                      "resolved": t("status_resolved"), "closed": t("status_closed")}
        status_combo["values"] = list(status_map.values())
        if ticket["status"] in status_map:
            status_combo.set(status_map[ticket["status"]])
        status_combo.pack(fill="x", pady=4)

        tk.Label(form, text=t("ticket_cost"), font=FONTS["body"], bg=COLORS["bg_card"]).pack(anchor="w")
        cost_entry = tk.Entry(form, font=FONTS["body"], bg=COLORS["bg_input"], relief="solid", bd=1)
        cost_entry.pack(fill="x", pady=4, ipady=4)
        cost_entry.insert(0, str(ticket["cost"]))

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=10)

        def save():
            save_btn.config(state="disabled")
            status_display = status_var.get()
            cost_text = cost_entry.get().strip()

            status_key = ticket["status"]
            for k, v in status_map.items():
                if v == status_display:
                    status_key = k
                    break

            cost = ticket["cost"]
            if cost_text:
                valid, result = validate_currency(cost_text)
                if not valid:
                    save_btn.config(state="normal")
                    show_error(t("error"), t(result))
                    return
                cost = result

            if status_key in ("resolved", "closed") and not ticket["resolved_at"]:
                execute_query(
                    "UPDATE maintenance_tickets SET status=?, cost=?, resolved_at=datetime('now','localtime') WHERE id=?",
                    (status_key, cost, int(ticket_id)))
            else:
                execute_query(
                    "UPDATE maintenance_tickets SET status=?, cost=? WHERE id=?",
                    (status_key, cost, int(ticket_id)))

            show_info(t("success"), t("ticket_updated"))
            dialog.destroy()
            self.refresh()

        save_btn.config(command=save)
