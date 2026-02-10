"""
==============================================
  Dashboard - Bilingual Daily Summary + ERP KPIs
==============================================
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database import execute_query
from i18n import t, get_lang
from ui_utils import (
    COLORS, FONTS, create_stat_card, create_section_header,
    create_scrollable_frame
)


class DashboardView:
    """Daily summary dashboard with ERP KPI cards, notifications, and auto-refresh."""

    def __init__(self, parent):
        self.parent = parent
        self._auto_refresh_id = None
        self._build_ui()
        self.refresh()
        self._schedule_auto_refresh()

    def _build_ui(self):
        """Build the dashboard layout."""
        self.canvas, self.main_frame = create_scrollable_frame(
            self.parent, bg=COLORS["bg_main"]
        )

        # ====== Page header ======
        header_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        header_frame.pack(fill="x", padx=20, pady=(15, 5))

        today_str = datetime.now().strftime("%Y-%m-%d")
        tk.Label(
            header_frame, text=f"{t('daily_summary')} - {today_str}",
            font=FONTS["title"], bg=COLORS["bg_main"], fg=COLORS["text_dark"]
        ).pack(side="left")

        refresh_btn = tk.Button(
            header_frame, text=t("refresh"), font=FONTS["small_bold"],
            bg=COLORS["accent"], fg=COLORS["text_light"],
            relief="flat", cursor="hand2", bd=0, padx=12, pady=4,
            command=self.refresh
        )
        refresh_btn.pack(side="right")

        # ====== Stat cards row ======
        self.stats_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        self.stats_frame.pack(fill="x", padx=20, pady=10)

        currency = t("currency")
        self.revenue_card = create_stat_card(
            self.stats_frame, t("total_revenue"), f"0 {currency}",
            COLORS["success"]
        )
        self.revenue_card.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.orders_card = create_stat_card(
            self.stats_frame, t("order_count"), "0",
            COLORS["info"]
        )
        self.orders_card.pack(side="left", fill="x", expand=True, padx=8)

        self.tables_card = create_stat_card(
            self.stats_frame, t("occupied_tables"), "0 / 30",
            COLORS["accent"]
        )
        self.tables_card.pack(side="left", fill="x", expand=True, padx=8)

        self.alerts_card = create_stat_card(
            self.stats_frame, t("stock_alerts"), "0",
            COLORS["danger"]
        )
        self.alerts_card.pack(side="left", fill="x", expand=True, padx=(8, 0))

        # ====== ERP KPI row ======
        self.erp_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        self.erp_frame.pack(fill="x", padx=20, pady=(0, 10))

        self.debt_card = create_stat_card(
            self.erp_frame, t("supplier_debt"), f"0 {currency}",
            COLORS["warning_dark"]
        )
        self.debt_card.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.maint_card = create_stat_card(
            self.erp_frame, t("pending_maintenance"), "0",
            COLORS["danger"]
        )
        self.maint_card.pack(side="left", fill="x", expand=True, padx=8)

        self.payroll_card = create_stat_card(
            self.erp_frame, t("payroll_liability"), f"0 {currency}",
            COLORS["info"]
        )
        self.payroll_card.pack(side="left", fill="x", expand=True, padx=(8, 0))

        # ====== Two-column section: Top Items + Low Stock ======
        mid_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        mid_frame.pack(fill="x", padx=20, pady=5)

        # -- Left: Top selling items --
        top_items_frame = tk.Frame(mid_frame, bg=COLORS["bg_card"],
                                   highlightbackground=COLORS["border_light"],
                                   highlightthickness=1)
        top_items_frame.pack(side="left", fill="both", expand=True, padx=(0, 8))

        top_header = tk.Frame(top_items_frame, bg=COLORS["info"], height=36)
        top_header.pack(fill="x")
        top_header.pack_propagate(False)
        tk.Label(top_header, text=t("top_selling_today"),
                 font=FONTS["body_bold"], bg=COLORS["info"],
                 fg=COLORS["text_light"]).pack(expand=True)

        self.top_items_container = tk.Frame(top_items_frame, bg=COLORS["bg_card"])
        self.top_items_container.pack(fill="both", expand=True, padx=10, pady=8)

        # -- Right: Low stock warnings --
        low_stock_frame = tk.Frame(mid_frame, bg=COLORS["bg_card"],
                                   highlightbackground=COLORS["border_light"],
                                   highlightthickness=1)
        low_stock_frame.pack(side="right", fill="both", expand=True, padx=(8, 0))

        low_header = tk.Frame(low_stock_frame, bg=COLORS["danger"], height=36)
        low_header.pack(fill="x")
        low_header.pack_propagate(False)
        tk.Label(low_header, text=t("low_stock_alerts"),
                 font=FONTS["body_bold"], bg=COLORS["danger"],
                 fg=COLORS["text_light"]).pack(expand=True)

        self.low_stock_container = tk.Frame(low_stock_frame, bg=COLORS["bg_card"])
        self.low_stock_container.pack(fill="both", expand=True, padx=10, pady=8)

        # ====== Recent orders section ======
        create_section_header(self.main_frame, t("recent_orders"), bg=COLORS["bg_main"])

        recent_frame = tk.Frame(self.main_frame, bg=COLORS["bg_card"],
                                highlightbackground=COLORS["border_light"],
                                highlightthickness=1)
        recent_frame.pack(fill="x", padx=20, pady=(0, 5))

        columns = ("id", "table", "items", "total", "status", "time")
        self.recent_tree = ttk.Treeview(
            recent_frame, columns=columns, show="headings",
            height=8, selectmode="browse"
        )

        self.recent_tree.heading("id", text=t("col_id"))
        self.recent_tree.heading("table", text=t("col_table"))
        self.recent_tree.heading("items", text=t("col_items"))
        self.recent_tree.heading("total", text=t("col_total"))
        self.recent_tree.heading("status", text=t("col_status"))
        self.recent_tree.heading("time", text=t("col_time"))

        self.recent_tree.column("id", width=50, anchor="center")
        self.recent_tree.column("table", width=80, anchor="center")
        self.recent_tree.column("items", width=70, anchor="center")
        self.recent_tree.column("total", width=100, anchor="center")
        self.recent_tree.column("status", width=80, anchor="center")
        self.recent_tree.column("time", width=120, anchor="center")

        self.recent_tree.tag_configure("paid", background="#d5f5e3")
        self.recent_tree.tag_configure("cancelled", background="#fadbd8")
        self.recent_tree.tag_configure("active", background="#fdebd0")

        scrollbar = ttk.Scrollbar(recent_frame, orient="vertical",
                                  command=self.recent_tree.yview)
        self.recent_tree.configure(yscrollcommand=scrollbar.set)
        self.recent_tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # ====== Notification bar ======
        self.notification_frame = tk.Frame(self.main_frame, bg=COLORS["warning_dark"])
        # Initially hidden - will pack when alerts exist
        self.notification_label = tk.Label(
            self.notification_frame, text="", font=FONTS["body_bold"],
            bg=COLORS["warning_dark"], fg=COLORS["text_light"], pady=8
        )
        self.notification_label.pack(fill="x", padx=20)

    def refresh(self):
        """Refresh all dashboard data."""
        self._load_stats()
        self._load_erp_stats()
        self._load_top_items()
        self._load_low_stock()
        self._load_recent_orders()
        self._update_notifications()

    def _load_stats(self):
        """Load today's summary statistics."""
        today = datetime.now().strftime("%Y-%m-%d")
        currency = t("currency")

        result = execute_query(
            """SELECT COUNT(*) as count, COALESCE(SUM(total), 0) as revenue
               FROM orders
               WHERE status='paid'
               AND created_at >= ? AND created_at <= ?""",
            (f"{today} 00:00:00", f"{today} 23:59:59"), fetchone=True
        )

        revenue = result["revenue"] if result else 0
        order_count = result["count"] if result else 0

        self.revenue_card.value_label.config(text=f"{revenue:.0f} {currency}")
        self.orders_card.value_label.config(text=str(order_count))

        occupied = execute_query(
            "SELECT COUNT(*) as count FROM tables_info WHERE status='occupied'",
            fetchone=True
        )
        occupied_count = occupied["count"] if occupied else 0
        self.tables_card.value_label.config(text=f"{occupied_count} / 30")

        low = execute_query(
            """SELECT COUNT(*) as count FROM inventory i
               JOIN menu m ON i.menu_item_id = m.id
               WHERE m.is_available = 1 AND i.quantity <= i.min_quantity""",
            fetchone=True
        )
        low_count = low["count"] if low else 0
        self.alerts_card.value_label.config(text=str(low_count))

    def _load_erp_stats(self):
        """Load ERP KPI statistics."""
        currency = t("currency")

        # Supplier debt
        try:
            debt = execute_query(
                "SELECT COALESCE(SUM(balance_due), 0) as total FROM invoices WHERE status != 'fully_paid'",
                fetchone=True
            )
            debt_val = debt["total"] if debt else 0
        except Exception:
            debt_val = 0
        self.debt_card.value_label.config(text=f"{debt_val:.0f} {currency}")

        # Pending maintenance
        try:
            maint = execute_query(
                "SELECT COUNT(*) as count FROM maintenance_tickets WHERE status IN ('open', 'in_progress')",
                fetchone=True
            )
            maint_val = maint["count"] if maint else 0
        except Exception:
            maint_val = 0
        self.maint_card.value_label.config(text=str(maint_val))

        # Payroll liability
        try:
            payroll = execute_query(
                "SELECT COALESCE(SUM(base_salary), 0) as total FROM employees WHERE is_active=1",
                fetchone=True
            )
            payroll_val = payroll["total"] if payroll else 0
        except Exception:
            payroll_val = 0
        self.payroll_card.value_label.config(text=f"{payroll_val:.0f} {currency}")

    def _load_top_items(self):
        """Load today's top-selling items."""
        for widget in self.top_items_container.winfo_children():
            widget.destroy()

        today = datetime.now().strftime("%Y-%m-%d")
        lang = get_lang()

        name_col = "m.name_en" if lang == "en" else "m.name"
        items = execute_query(
            f"""SELECT {name_col} as display_name, m.name, SUM(oi.quantity) as total_qty,
                      SUM(oi.subtotal) as total_revenue
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN menu m ON oi.menu_item_id = m.id
               WHERE o.status = 'paid'
               AND o.created_at >= ? AND o.created_at <= ?
               GROUP BY oi.menu_item_id
               ORDER BY total_qty DESC
               LIMIT 8""",
            (f"{today} 00:00:00", f"{today} 23:59:59"), fetch=True
        )

        if not items:
            tk.Label(
                self.top_items_container, text=t("no_sales_today"),
                font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]
            ).pack(pady=15)
            return

        currency = t("currency")
        rank_colors = [COLORS["accent"], COLORS["info"], COLORS["success"]]

        for idx, item in enumerate(items):
            bg = COLORS["row_even"] if idx % 2 == 0 else COLORS["row_odd"]
            row = tk.Frame(self.top_items_container, bg=bg)
            row.pack(fill="x", pady=1)

            rank_color = rank_colors[idx] if idx < 3 else COLORS["text_muted"]
            tk.Label(
                row, text=f"{idx + 1}", font=FONTS["body_bold"],
                bg=bg, fg=rank_color, width=3
            ).pack(side="left", padx=4)

            display_name = item["display_name"] or item["name"]
            tk.Label(
                row, text=display_name, font=FONTS["body"],
                bg=bg, fg=COLORS["text_dark"], anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=4, pady=3)

            tk.Label(
                row, text=f"{item['total_qty']}x",
                font=FONTS["body_bold"], bg=bg, fg=COLORS["info"]
            ).pack(side="right", padx=4)

            tk.Label(
                row, text=f"{item['total_revenue']:.0f} {currency}",
                font=FONTS["small"], bg=bg, fg=COLORS["text_muted"]
            ).pack(side="right", padx=4)

    def _load_low_stock(self):
        """Load items with stock below minimum threshold."""
        for widget in self.low_stock_container.winfo_children():
            widget.destroy()

        lang = get_lang()
        name_col = "m.name_en" if lang == "en" else "m.name"

        items = execute_query(
            f"""SELECT {name_col} as display_name, m.name, i.quantity, i.min_quantity
               FROM inventory i
               JOIN menu m ON i.menu_item_id = m.id
               WHERE m.is_available = 1 AND i.quantity <= i.min_quantity
               ORDER BY i.quantity ASC
               LIMIT 10""",
            fetch=True
        )

        if not items:
            tk.Label(
                self.low_stock_container, text=t("all_items_available"),
                font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["success"]
            ).pack(pady=15)
            return

        for item in items:
            qty = item["quantity"]
            bg = COLORS["bg_card"]

            row = tk.Frame(self.low_stock_container, bg=bg)
            row.pack(fill="x", pady=1)

            display_name = item["display_name"] or item["name"]
            tk.Label(
                row, text=display_name, font=FONTS["body"],
                bg=bg, fg=COLORS["text_dark"], anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=4, pady=3)

            badge_color = COLORS["danger"] if qty <= 0 else COLORS["warning_dark"]
            badge_text = t("depleted") if qty <= 0 else t("unit_count", qty=qty)
            tk.Label(
                row, text=badge_text, font=FONTS["small_bold"],
                bg=badge_color, fg=COLORS["text_light"],
                padx=6, pady=1
            ).pack(side="right", padx=4, pady=2)

    def _load_recent_orders(self):
        """Load the most recent orders (today)."""
        for item in self.recent_tree.get_children():
            self.recent_tree.delete(item)

        today = datetime.now().strftime("%Y-%m-%d")
        currency = t("currency")

        orders = execute_query(
            """SELECT o.id, t.table_number, o.total, o.status, o.created_at,
                      COUNT(oi.id) as item_count
               FROM orders o
               LEFT JOIN tables_info t ON o.table_id = t.id
               LEFT JOIN order_items oi ON o.id = oi.order_id
               WHERE o.created_at >= ? AND o.created_at <= ?
               GROUP BY o.id
               ORDER BY o.created_at DESC
               LIMIT 20""",
            (f"{today} 00:00:00", f"{today} 23:59:59"), fetch=True
        )

        for order in orders:
            status_map = {
                "paid": t("status_paid"),
                "cancelled": t("status_cancelled"),
                "active": t("status_active")
            }
            status_text = status_map.get(order["status"], order["status"])
            tag = order["status"] if order["status"] in ("paid", "cancelled", "active") else ""

            created = order["created_at"] or ""
            time_part = created.split(" ")[1] if " " in created else created

            table_text = t("table_num", num=order['table_number']) if order["table_number"] else "-"

            self.recent_tree.insert("", "end", values=(
                f"#{order['id']}",
                table_text,
                order["item_count"],
                f"{order['total']:.0f} {currency}",
                status_text,
                time_part
            ), tags=(tag,))

    def _update_notifications(self):
        """Update notification bar with low stock and overdue invoice alerts."""
        alerts = []

        # Low stock count
        try:
            low = execute_query(
                """SELECT COUNT(*) as count FROM inventory i
                   JOIN menu m ON i.menu_item_id = m.id
                   WHERE m.is_available = 1 AND i.quantity <= i.min_quantity""",
                fetchone=True
            )
            low_count = low["count"] if low else 0
            if low_count > 0:
                alerts.append(t("notification_low_stock", count=low_count))
        except Exception:
            pass

        # Overdue invoices count
        try:
            overdue = execute_query(
                "SELECT COUNT(*) as count FROM invoices WHERE status='overdue'",
                fetchone=True
            )
            overdue_count = overdue["count"] if overdue else 0
            if overdue_count > 0:
                alerts.append(t("notification_overdue", count=overdue_count))
        except Exception:
            pass

        if alerts:
            self.notification_label.config(text=" | ".join(alerts))
            self.notification_frame.pack(fill="x", padx=20, pady=(5, 15))
        else:
            self.notification_frame.pack_forget()

    def _schedule_auto_refresh(self):
        """Schedule auto-refresh every 60 seconds."""
        self._auto_refresh_id = self.parent.after(60000, self._auto_refresh_tick)

    def _auto_refresh_tick(self):
        """Auto-refresh tick — refreshes data and reschedules."""
        try:
            self.refresh()
            self._auto_refresh_id = self.parent.after(60000, self._auto_refresh_tick)
        except tk.TclError:
            # Widget was destroyed, stop refreshing
            pass

    def destroy(self):
        """Clean up dashboard widgets and cancel pending auto-refresh."""
        if self._auto_refresh_id is not None:
            try:
                self.parent.after_cancel(self._auto_refresh_id)
            except (tk.TclError, ValueError):
                pass
            self._auto_refresh_id = None
        if self.canvas:
            self.canvas.destroy()
