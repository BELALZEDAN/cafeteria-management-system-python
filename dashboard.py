"""
==============================================
  Dashboard - Daily Summary View (NEW MODULE)
==============================================
ARCHITECTURE:
This is a new module that provides a real-time overview of:
- Today's revenue, order count, and occupied tables
- Top-selling items ranked by quantity sold today
- Low-stock warnings (items below minimum threshold)
- Recent orders list

This view is the default landing page after login,
accessible from the sidebar navigation.
"""

import tkinter as tk
from tkinter import ttk
from datetime import datetime
from database import execute_query
from ui_utils import (
    COLORS, FONTS, create_stat_card, create_section_header,
    create_scrollable_frame
)


class DashboardView:
    """Daily summary dashboard showing key metrics at a glance."""

    def __init__(self, parent):
        self.parent = parent
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        """Build the dashboard layout."""
        # Main scrollable container
        self.canvas, self.main_frame = create_scrollable_frame(
            self.parent, bg=COLORS["bg_main"]
        )

        # ====== Page header ======
        header_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        header_frame.pack(fill="x", padx=20, pady=(15, 5))

        today_str = datetime.now().strftime("%Y-%m-%d")
        tk.Label(
            header_frame, text=f"ملخص اليوم - {today_str}",
            font=FONTS["title"], bg=COLORS["bg_main"], fg=COLORS["text_dark"]
        ).pack(side="left")

        # Refresh button
        refresh_btn = tk.Button(
            header_frame, text="تحديث", font=FONTS["small_bold"],
            bg=COLORS["accent"], fg=COLORS["text_light"],
            relief="flat", cursor="hand2", bd=0, padx=12, pady=4,
            command=self.refresh
        )
        refresh_btn.pack(side="right")

        # ====== Stat cards row ======
        self.stats_frame = tk.Frame(self.main_frame, bg=COLORS["bg_main"])
        self.stats_frame.pack(fill="x", padx=20, pady=10)

        self.revenue_card = create_stat_card(
            self.stats_frame, "إجمالي الدخل", "0 ل.س",
            COLORS["success"], icon="💰"
        )
        self.revenue_card.pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.orders_card = create_stat_card(
            self.stats_frame, "عدد الطلبات", "0",
            COLORS["info"], icon="📋"
        )
        self.orders_card.pack(side="left", fill="x", expand=True, padx=8)

        self.tables_card = create_stat_card(
            self.stats_frame, "طاولات مشغولة", "0 / 30",
            COLORS["accent"], icon="🪑"
        )
        self.tables_card.pack(side="left", fill="x", expand=True, padx=8)

        self.alerts_card = create_stat_card(
            self.stats_frame, "تنبيهات المخزون", "0",
            COLORS["danger"], icon="⚠️"
        )
        self.alerts_card.pack(side="left", fill="x", expand=True, padx=(8, 0))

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
        tk.Label(top_header, text="الأصناف الأكثر مبيعاً اليوم",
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
        tk.Label(low_header, text="تنبيهات المخزون المنخفض",
                 font=FONTS["body_bold"], bg=COLORS["danger"],
                 fg=COLORS["text_light"]).pack(expand=True)

        self.low_stock_container = tk.Frame(low_stock_frame, bg=COLORS["bg_card"])
        self.low_stock_container.pack(fill="both", expand=True, padx=10, pady=8)

        # ====== Recent orders section ======
        create_section_header(self.main_frame, "آخر الطلبات", bg=COLORS["bg_main"])

        recent_frame = tk.Frame(self.main_frame, bg=COLORS["bg_card"],
                                highlightbackground=COLORS["border_light"],
                                highlightthickness=1)
        recent_frame.pack(fill="x", padx=20, pady=(0, 15))

        columns = ("id", "table", "items", "total", "status", "time")
        self.recent_tree = ttk.Treeview(
            recent_frame, columns=columns, show="headings",
            height=8, selectmode="browse"
        )

        self.recent_tree.heading("id", text="#")
        self.recent_tree.heading("table", text="الطاولة")
        self.recent_tree.heading("items", text="الأصناف")
        self.recent_tree.heading("total", text="المبلغ")
        self.recent_tree.heading("status", text="الحالة")
        self.recent_tree.heading("time", text="الوقت")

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

    def refresh(self):
        """Refresh all dashboard data."""
        self._load_stats()
        self._load_top_items()
        self._load_low_stock()
        self._load_recent_orders()

    def _load_stats(self):
        """Load today's summary statistics."""
        today = datetime.now().strftime("%Y-%m-%d")

        # Revenue and order count (paid orders today)
        result = execute_query(
            """SELECT COUNT(*) as count, COALESCE(SUM(total), 0) as revenue
               FROM orders
               WHERE status='paid'
               AND created_at >= ? AND created_at <= ?""",
            (f"{today} 00:00:00", f"{today} 23:59:59"), fetchone=True
        )

        revenue = result["revenue"] if result else 0
        order_count = result["count"] if result else 0

        self.revenue_card.value_label.config(text=f"{revenue:.0f} ل.س")
        self.orders_card.value_label.config(text=str(order_count))

        # Occupied tables
        occupied = execute_query(
            "SELECT COUNT(*) as count FROM tables_info WHERE status='occupied'",
            fetchone=True
        )
        occupied_count = occupied["count"] if occupied else 0
        self.tables_card.value_label.config(text=f"{occupied_count} / 30")

        # Low stock alerts
        low = execute_query(
            """SELECT COUNT(*) as count FROM inventory i
               JOIN menu m ON i.menu_item_id = m.id
               WHERE m.is_available = 1 AND i.quantity <= i.min_quantity""",
            fetchone=True
        )
        low_count = low["count"] if low else 0
        self.alerts_card.value_label.config(text=str(low_count))

    def _load_top_items(self):
        """Load today's top-selling items by quantity."""
        for widget in self.top_items_container.winfo_children():
            widget.destroy()

        today = datetime.now().strftime("%Y-%m-%d")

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
               LIMIT 8""",
            (f"{today} 00:00:00", f"{today} 23:59:59"), fetch=True
        )

        if not items:
            tk.Label(
                self.top_items_container, text="لا توجد مبيعات اليوم",
                font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]
            ).pack(pady=15)
            return

        # Rank colors for top 3
        rank_colors = [COLORS["accent"], COLORS["info"], COLORS["success"]]

        for idx, item in enumerate(items):
            bg = COLORS["row_even"] if idx % 2 == 0 else COLORS["row_odd"]
            row = tk.Frame(self.top_items_container, bg=bg)
            row.pack(fill="x", pady=1)

            # Rank number
            rank_color = rank_colors[idx] if idx < 3 else COLORS["text_muted"]
            tk.Label(
                row, text=f"{idx + 1}", font=FONTS["body_bold"],
                bg=bg, fg=rank_color, width=3
            ).pack(side="left", padx=4)

            # Item name
            tk.Label(
                row, text=item["name"], font=FONTS["body"],
                bg=bg, fg=COLORS["text_dark"], anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=4, pady=3)

            # Quantity sold
            tk.Label(
                row, text=f"{item['total_qty']}x",
                font=FONTS["body_bold"], bg=bg, fg=COLORS["info"]
            ).pack(side="right", padx=4)

            # Revenue
            tk.Label(
                row, text=f"{item['total_revenue']:.0f} ل.س",
                font=FONTS["small"], bg=bg, fg=COLORS["text_muted"]
            ).pack(side="right", padx=4)

    def _load_low_stock(self):
        """Load items with stock below minimum threshold."""
        for widget in self.low_stock_container.winfo_children():
            widget.destroy()

        items = execute_query(
            """SELECT m.name, i.quantity, i.min_quantity
               FROM inventory i
               JOIN menu m ON i.menu_item_id = m.id
               WHERE m.is_available = 1 AND i.quantity <= i.min_quantity
               ORDER BY i.quantity ASC
               LIMIT 10""",
            fetch=True
        )

        if not items:
            tk.Label(
                self.low_stock_container, text="جميع الأصناف متوفرة",
                font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["success"]
            ).pack(pady=15)
            return

        for item in items:
            qty = item["quantity"]
            bg = COLORS["bg_card"]

            row = tk.Frame(self.low_stock_container, bg=bg)
            row.pack(fill="x", pady=1)

            # Item name
            tk.Label(
                row, text=item["name"], font=FONTS["body"],
                bg=bg, fg=COLORS["text_dark"], anchor="w"
            ).pack(side="left", fill="x", expand=True, padx=4, pady=3)

            # Stock badge
            badge_color = COLORS["danger"] if qty <= 0 else COLORS["warning_dark"]
            badge_text = "نفذ" if qty <= 0 else f"{qty} وحدة"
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
                "paid": "مدفوع",
                "cancelled": "ملغي",
                "active": "نشط"
            }
            status_text = status_map.get(order["status"], order["status"])
            tag = order["status"] if order["status"] in ("paid", "cancelled", "active") else ""

            # Extract time from datetime string
            created = order["created_at"] or ""
            time_part = created.split(" ")[1] if " " in created else created

            self.recent_tree.insert("", "end", values=(
                f"#{order['id']}",
                f"طاولة {order['table_number']}" if order["table_number"] else "-",
                order["item_count"],
                f"{order['total']:.0f} ل.س",
                status_text,
                time_part
            ), tags=(tag,))

    def destroy(self):
        """Clean up dashboard widgets."""
        if self.canvas:
            self.canvas.destroy()
