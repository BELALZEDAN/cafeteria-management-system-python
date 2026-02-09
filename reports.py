"""
==============================================
  Reports & Analytics - Enhanced Inline View
==============================================
ARCHITECTURE CHANGES:
- Now renders as inline panel for sidebar navigation
- Enhanced stats with top-selling items analysis
- Period selection: today / week / month
- Color-coded order list with status badges
- Summary metrics with modern stat cards
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime, timedelta
from database import execute_query
from ui_utils import (
    COLORS, FONTS, create_styled_button, create_stat_card
)


class ReportsView:
    """Inline reports and analytics view."""

    def __init__(self, parent):
        self.parent = parent
        self._build_ui()
        self._show_today()

    def _build_ui(self):
        """Build the reports view."""
        # ====== Header ======
        header = tk.Frame(self.parent, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(
            header, text="التقارير والإحصائيات",
            font=FONTS["header"], bg=COLORS["primary"], fg=COLORS["text_light"],
            pady=12
        ).pack()

        # ====== Period buttons ======
        period_frame = tk.Frame(self.parent, bg=COLORS["bg_main"])
        period_frame.pack(fill="x", padx=15, pady=8)

        self.period_buttons = {}
        periods = [
            ("today", "اليوم", self._show_today),
            ("week", "هذا الأسبوع", self._show_week),
            ("month", "هذا الشهر", self._show_month),
        ]

        for key, text, cmd in periods:
            btn = create_styled_button(
                period_frame, text, cmd,
                color="primary_light", width=12, font_key="small_bold"
            )
            btn.pack(side="left", padx=4, fill="x", expand=True)
            self.period_buttons[key] = btn

        # ====== Stat cards ======
        stats_frame = tk.Frame(self.parent, bg=COLORS["bg_main"])
        stats_frame.pack(fill="x", padx=15, pady=5)

        self.orders_card = create_stat_card(
            stats_frame, "الطلبات المدفوعة", "0",
            COLORS["info"], icon="📋"
        )
        self.orders_card.pack(side="left", fill="x", expand=True, padx=(0, 5))

        self.income_card = create_stat_card(
            stats_frame, "إجمالي الدخل", "0 ل.س",
            COLORS["success"], icon="💰"
        )
        self.income_card.pack(side="left", fill="x", expand=True, padx=5)

        self.cancelled_card = create_stat_card(
            stats_frame, "ملغاة", "0",
            COLORS["danger"], icon="❌"
        )
        self.cancelled_card.pack(side="left", fill="x", expand=True, padx=5)

        self.avg_card = create_stat_card(
            stats_frame, "متوسط الطلب", "0 ل.س",
            COLORS["accent"], icon="📊"
        )
        self.avg_card.pack(side="left", fill="x", expand=True, padx=(5, 0))

        # ====== Period label ======
        self.period_label = tk.Label(
            self.parent, text="", font=FONTS["subtitle"],
            bg=COLORS["bg_main"], fg=COLORS["text_dark"]
        )
        self.period_label.pack(pady=(8, 4))

        # ====== Top items for period ======
        top_frame = tk.Frame(self.parent, bg=COLORS["bg_card"],
                             highlightbackground=COLORS["border_light"],
                             highlightthickness=1)
        top_frame.pack(fill="x", padx=15, pady=(0, 5))

        top_header = tk.Frame(top_frame, bg=COLORS["accent"], height=30)
        top_header.pack(fill="x")
        top_header.pack_propagate(False)
        tk.Label(top_header, text="الأصناف الأكثر مبيعاً في الفترة",
                 font=FONTS["small_bold"], bg=COLORS["accent"],
                 fg=COLORS["text_light"]).pack(expand=True)

        self.top_items_frame = tk.Frame(top_frame, bg=COLORS["bg_card"])
        self.top_items_frame.pack(fill="x", padx=8, pady=5)

        # ====== Orders detail table ======
        tree_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        tree_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))

        columns = ("id", "table", "items", "total", "status", "date")
        self.tree = ttk.Treeview(
            tree_frame, columns=columns, show="headings",
            height=10, selectmode="browse"
        )

        self.tree.heading("id", text="# الطلب")
        self.tree.heading("table", text="الطاولة")
        self.tree.heading("items", text="الأصناف")
        self.tree.heading("total", text="المبلغ")
        self.tree.heading("status", text="الحالة")
        self.tree.heading("date", text="التاريخ")

        self.tree.column("id", width=70, anchor="center")
        self.tree.column("table", width=80, anchor="center")
        self.tree.column("items", width=70, anchor="center")
        self.tree.column("total", width=100, anchor="center")
        self.tree.column("status", width=80, anchor="center")
        self.tree.column("date", width=140, anchor="center")

        scrollbar = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.tag_configure("paid", background="#d5f5e3")
        self.tree.tag_configure("cancelled", background="#fadbd8")

    def _update_period_buttons(self, active_key):
        """Highlight the active period button."""
        for key, btn in self.period_buttons.items():
            if key == active_key:
                btn.config(bg=COLORS["accent"])
            else:
                btn.config(bg=COLORS["primary_light"])

    def _load_data(self, date_from, date_to, period_name, period_key):
        """Load data for a specified date range."""
        self._update_period_buttons(period_key)
        self.period_label.config(text=period_name)

        # Clear orders table
        for item in self.tree.get_children():
            self.tree.delete(item)

        # Fetch orders
        orders = execute_query(
            """SELECT o.id, t.table_number, o.total, o.status, o.created_at,
                      COUNT(oi.id) as item_count
               FROM orders o
               LEFT JOIN tables_info t ON o.table_id = t.id
               LEFT JOIN order_items oi ON o.id = oi.order_id
               WHERE o.created_at >= ? AND o.created_at <= ?
               GROUP BY o.id
               ORDER BY o.created_at DESC""",
            (date_from, date_to), fetch=True
        )

        # Calculate stats
        total_income = 0
        paid_count = 0
        cancelled_count = 0

        for order in orders:
            status_text = {
                "paid": "مدفوع",
                "cancelled": "ملغي",
                "active": "نشط"
            }.get(order["status"], order["status"])

            tag = order["status"] if order["status"] in ("paid", "cancelled") else ""

            self.tree.insert("", "end", values=(
                f"#{order['id']}",
                f"طاولة {order['table_number']}" if order["table_number"] else "-",
                order["item_count"],
                f"{order['total']:.0f} ل.س",
                status_text,
                order["created_at"] or "-"
            ), tags=(tag,))

            if order["status"] == "paid":
                total_income += order["total"]
                paid_count += 1
            elif order["status"] == "cancelled":
                cancelled_count += 1

        avg = total_income / paid_count if paid_count > 0 else 0

        # Update stat cards
        self.orders_card.value_label.config(text=str(paid_count))
        self.income_card.value_label.config(text=f"{total_income:.0f} ل.س")
        self.cancelled_card.value_label.config(text=str(cancelled_count))
        self.avg_card.value_label.config(text=f"{avg:.0f} ل.س")

        # Load top items for this period
        self._load_top_items(date_from, date_to)

    def _load_top_items(self, date_from, date_to):
        """Load top-selling items for the current period."""
        for widget in self.top_items_frame.winfo_children():
            widget.destroy()

        items = execute_query(
            """SELECT m.name, SUM(oi.quantity) as total_qty,
                      SUM(oi.subtotal) as total_revenue
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN menu m ON oi.menu_item_id = m.id
               WHERE o.status = 'paid'
               AND o.created_at >= ? AND o.created_at <= ?
               GROUP BY oi.menu_item_id
               ORDER BY total_qty DESC
               LIMIT 5""",
            (date_from, date_to), fetch=True
        )

        if not items:
            tk.Label(
                self.top_items_frame, text="لا توجد مبيعات في هذه الفترة",
                font=FONTS["small"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]
            ).pack(pady=5)
            return

        # Display as horizontal badges
        row = tk.Frame(self.top_items_frame, bg=COLORS["bg_card"])
        row.pack(fill="x")

        rank_colors = [COLORS["accent"], COLORS["info"], COLORS["success"],
                       COLORS["primary_light"], COLORS["text_muted"]]

        for idx, item in enumerate(items):
            color = rank_colors[idx] if idx < len(rank_colors) else COLORS["text_muted"]
            badge = tk.Frame(row, bg=color)
            badge.pack(side="left", padx=3, pady=3)
            tk.Label(
                badge, text=f"{idx+1}. {item['name']} ({item['total_qty']}x)",
                font=FONTS["small_bold"], bg=color, fg=COLORS["text_light"],
                padx=6, pady=2
            ).pack()

    def _show_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        self._load_data(
            f"{today} 00:00:00", f"{today} 23:59:59",
            f"تقرير اليوم - {today}", "today"
        )

    def _show_week(self):
        today = datetime.now()
        week_start = today - timedelta(days=today.weekday())
        self._load_data(
            week_start.strftime("%Y-%m-%d 00:00:00"),
            today.strftime("%Y-%m-%d 23:59:59"),
            f"تقرير الأسبوع ({week_start.strftime('%Y-%m-%d')} إلى {today.strftime('%Y-%m-%d')})",
            "week"
        )

    def _show_month(self):
        today = datetime.now()
        month_start = today.replace(day=1)
        self._load_data(
            month_start.strftime("%Y-%m-%d 00:00:00"),
            today.strftime("%Y-%m-%d 23:59:59"),
            f"تقرير الشهر ({month_start.strftime('%Y-%m-%d')} إلى {today.strftime('%Y-%m-%d')})",
            "month"
        )
