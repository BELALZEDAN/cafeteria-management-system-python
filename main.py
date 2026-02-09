"""
==============================================
  Main Application - Sidebar Navigation Layout
==============================================
ARCHITECTURE CHANGES:
- Sidebar-based navigation replacing top bar tools
- Views switch in a main content area (dashboard, POS, inventory, reports, users)
- Dashboard is the default landing view after login
- All views are inline (no popup windows for major features)
- Clean separation: sidebar handles nav, content area handles views
- TTK theme initialized at startup for consistent modern look

LAYOUT:
┌──────────┬──────────────────────────────────────┐
│ SIDEBAR  │     MAIN CONTENT AREA                │
│          │                                      │
│ [Logo]   │  Switches between:                   │
│          │  1. Dashboard (default)              │
│ Dashboard│  2. POS (tables | order | menu)      │
│ POS      │  3. Inventory management             │
│ Inventory│  4. Reports & analytics              │
│ Reports  │  5. User management (admin only)     │
│ Users    │                                      │
│          │                                      │
│ [User]   │                                      │
│ [Logout] │                                      │
└──────────┴──────────────────────────────────────┘
"""

import tkinter as tk
from database import initialize_database, execute_query, hash_password
from login import LoginWindow
from dashboard import DashboardView
from tables import TablesPanel
from menu import MenuPanel
from orders import OrderPanel
from inventory import InventoryView
from reports import ReportsView
from ui_utils import (
    COLORS, FONTS, SIDEBAR_WIDTH,
    setup_ttk_theme, center_window,
    ask_confirm, show_info, show_error,
    create_styled_button, create_label_entry
)


class CafeteriaApp:
    """Main application with sidebar navigation."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.user = None
        self.active_view = None
        self.nav_buttons = {}

        # Initialize database
        initialize_database()

        # Setup modern ttk theme
        setup_ttk_theme()

        # Show login
        self._show_login()

    def _show_login(self):
        """Show the login window."""
        self.login_window = tk.Toplevel(self.root)
        self.login_window.protocol("WM_DELETE_WINDOW", self._on_closing)
        LoginWindow(self.login_window, self._on_login_success)

    def _on_login_success(self, user_data):
        """Handle successful login - build main UI."""
        self.user = user_data
        self.login_window.destroy()

        # Setup main window
        self.root.deiconify()
        self.root.title("نظام إدارة الكافتيريا")
        self.root.configure(bg=COLORS["bg_main"])

        try:
            self.root.state("zoomed")
        except tk.TclError:
            center_window(self.root, 1280, 720)

        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self._build_main_ui()

    def _build_main_ui(self):
        """Build the sidebar + content area layout."""
        # ====== Sidebar ======
        self.sidebar = tk.Frame(self.root, bg=COLORS["sidebar_bg"], width=SIDEBAR_WIDTH)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        self._build_sidebar()

        # ====== Content area ======
        self.content_area = tk.Frame(self.root, bg=COLORS["bg_main"])
        self.content_area.pack(side="left", fill="both", expand=True)

        # Show dashboard by default
        self._show_dashboard()

    def _build_sidebar(self):
        """Build the sidebar with navigation items."""
        # ---- Logo / Title ----
        logo_frame = tk.Frame(self.sidebar, bg=COLORS["accent"], height=60)
        logo_frame.pack(fill="x")
        logo_frame.pack_propagate(False)

        tk.Label(
            logo_frame, text="كافتيريا",
            font=FONTS["sidebar_title"], bg=COLORS["accent"],
            fg=COLORS["text_light"]
        ).pack(expand=True)

        # ---- Divider ----
        tk.Frame(self.sidebar, bg=COLORS["sidebar_hover"], height=1).pack(fill="x")

        # ---- Navigation items ----
        nav_items = [
            ("dashboard", "الرئيسية", self._show_dashboard),
            ("pos", "نقطة البيع", self._show_pos),
        ]

        # Admin-only items
        if self.user["role"] == "admin":
            nav_items.append(("inventory", "المخزون", self._show_inventory))

        nav_items.append(("reports", "التقارير", self._show_reports))

        if self.user["role"] == "admin":
            nav_items.append(("users", "المستخدمين", self._show_users))

        nav_frame = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"])
        nav_frame.pack(fill="x", pady=10)

        for key, text, command in nav_items:
            btn = tk.Button(
                nav_frame, text=text,
                font=FONTS["nav_item"], bg=COLORS["sidebar_bg"],
                fg=COLORS["text_light"], activebackground=COLORS["sidebar_active"],
                activeforeground=COLORS["text_light"],
                relief="flat", cursor="hand2", anchor="w",
                padx=20, pady=10, bd=0, highlightthickness=0,
                command=command
            )
            btn.pack(fill="x")

            # Hover effects
            btn.bind("<Enter>", lambda e, b=btn: b.config(bg=COLORS["sidebar_hover"]))
            btn.bind("<Leave>", lambda e, b=btn, k=key: b.config(
                bg=COLORS["sidebar_active"] if k == self.active_view else COLORS["sidebar_bg"]
            ))

            self.nav_buttons[key] = btn

        # ---- Bottom section: user info + logout ----
        bottom = tk.Frame(self.sidebar, bg=COLORS["sidebar_bg"])
        bottom.pack(side="bottom", fill="x", pady=10)

        # Divider
        tk.Frame(bottom, bg=COLORS["sidebar_hover"], height=1).pack(fill="x", padx=15, pady=(0, 10))

        # User info
        role_text = "مدير النظام" if self.user["role"] == "admin" else "كاشير"
        tk.Label(
            bottom, text=self.user["full_name"],
            font=FONTS["body_bold"], bg=COLORS["sidebar_bg"],
            fg=COLORS["text_light"]
        ).pack(padx=15, anchor="w")

        tk.Label(
            bottom, text=role_text,
            font=FONTS["small"], bg=COLORS["sidebar_bg"],
            fg=COLORS["primary_light"]
        ).pack(padx=15, anchor="w")

        # Logout button
        logout_btn = tk.Button(
            bottom, text="تسجيل الخروج",
            font=FONTS["small_bold"], bg=COLORS["danger"],
            fg=COLORS["text_light"], relief="flat", cursor="hand2",
            bd=0, padx=15, pady=5, highlightthickness=0,
            command=self._logout
        )
        logout_btn.pack(fill="x", padx=15, pady=(10, 0))
        logout_btn.bind("<Enter>", lambda e: logout_btn.config(bg="#c0392b"))
        logout_btn.bind("<Leave>", lambda e: logout_btn.config(bg=COLORS["danger"]))

    def _update_nav_highlight(self, active_key):
        """Highlight the active navigation item."""
        self.active_view = active_key
        for key, btn in self.nav_buttons.items():
            if key == active_key:
                btn.config(bg=COLORS["sidebar_active"], font=FONTS["nav_item_bold"])
            else:
                btn.config(bg=COLORS["sidebar_bg"], font=FONTS["nav_item"])

    def _clear_content(self):
        """Clear the content area for a new view."""
        for widget in self.content_area.winfo_children():
            widget.destroy()

    # ==================================================
    #  View Switching Methods
    # ==================================================

    def _show_dashboard(self):
        """Show the Dashboard / Daily Summary view."""
        self._clear_content()
        self._update_nav_highlight("dashboard")
        DashboardView(self.content_area)

    def _show_pos(self):
        """Show the POS view (Tables + Order + Menu in 3 columns)."""
        self._clear_content()
        self._update_nav_highlight("pos")

        # 3-column POS layout
        pos_frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        pos_frame.pack(fill="both", expand=True, padx=5, pady=5)

        # -- Left: Tables --
        left_outer = tk.Frame(pos_frame, bg=COLORS["bg_main"])
        left_outer.pack(side="left", fill="both", padx=3)

        left_header = tk.Frame(left_outer, bg=COLORS["primary"])
        left_header.pack(fill="x")
        tk.Label(left_header, text="الطاولات", font=FONTS["subtitle"],
                 bg=COLORS["primary"], fg=COLORS["text_light"], pady=6).pack()

        left_content = tk.Frame(left_outer, bg=COLORS["bg_card"],
                                highlightbackground=COLORS["border_light"],
                                highlightthickness=1, width=300)
        left_content.pack(fill="both", expand=True)
        left_content.pack_propagate(False)

        self.tables_panel = TablesPanel(left_content, self._on_table_click)

        # -- Center: Current Order --
        center_outer = tk.Frame(pos_frame, bg=COLORS["bg_main"])
        center_outer.pack(side="left", fill="both", expand=True, padx=3)

        center_header = tk.Frame(center_outer, bg=COLORS["primary"])
        center_header.pack(fill="x")
        tk.Label(center_header, text="الطلب الحالي", font=FONTS["subtitle"],
                 bg=COLORS["primary"], fg=COLORS["text_light"], pady=6).pack()

        center_content = tk.Frame(center_outer, bg=COLORS["bg_card"],
                                  highlightbackground=COLORS["border_light"],
                                  highlightthickness=1)
        center_content.pack(fill="both", expand=True)

        self.order_panel = OrderPanel(center_content, self.user["id"], self._on_order_complete)

        # -- Right: Menu --
        right_outer = tk.Frame(pos_frame, bg=COLORS["bg_main"])
        right_outer.pack(side="right", fill="both", padx=3)

        right_header = tk.Frame(right_outer, bg=COLORS["primary"])
        right_header.pack(fill="x")
        tk.Label(right_header, text="المنيو", font=FONTS["subtitle"],
                 bg=COLORS["primary"], fg=COLORS["text_light"], pady=6).pack()

        right_content = tk.Frame(right_outer, bg=COLORS["bg_card"],
                                 highlightbackground=COLORS["border_light"],
                                 highlightthickness=1, width=340)
        right_content.pack(fill="both", expand=True)
        right_content.pack_propagate(False)

        self.menu_panel = MenuPanel(right_content, self._on_menu_item_click, self.user["role"])

    def _show_inventory(self):
        """Show the Inventory management view (admin only)."""
        self._clear_content()
        self._update_nav_highlight("inventory")

        inv_frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        inv_frame.pack(fill="both", expand=True)
        InventoryView(inv_frame)

    def _show_reports(self):
        """Show the Reports & Analytics view."""
        self._clear_content()
        self._update_nav_highlight("reports")

        rep_frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        rep_frame.pack(fill="both", expand=True)
        ReportsView(rep_frame)

    def _show_users(self):
        """Show the User Management view (admin only)."""
        self._clear_content()
        self._update_nav_highlight("users")

        users_frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        users_frame.pack(fill="both", expand=True)

        # Header
        header = tk.Frame(users_frame, bg=COLORS["primary"])
        header.pack(fill="x")
        tk.Label(
            header, text="إدارة المستخدمين",
            font=FONTS["header"], bg=COLORS["primary"], fg=COLORS["text_light"],
            pady=12
        ).pack()

        # Two sections: Add user form + Users list
        content = tk.Frame(users_frame, bg=COLORS["bg_main"])
        content.pack(fill="both", expand=True, padx=15, pady=10)

        # -- Add user form --
        form_card = tk.Frame(content, bg=COLORS["bg_card"],
                             highlightbackground=COLORS["border_light"],
                             highlightthickness=1)
        form_card.pack(fill="x", pady=(0, 10))

        form_header = tk.Frame(form_card, bg=COLORS["accent"], height=36)
        form_header.pack(fill="x")
        form_header.pack_propagate(False)
        tk.Label(form_header, text="إضافة مستخدم جديد",
                 font=FONTS["body_bold"], bg=COLORS["accent"],
                 fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(form_card, bg=COLORS["bg_card"])
        form.pack(fill="x", padx=20, pady=10)

        # Row 1: Name + Username
        row1 = tk.Frame(form, bg=COLORS["bg_card"])
        row1.pack(fill="x", pady=3)

        tk.Label(row1, text="الاسم الكامل:", font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left")
        name_entry = tk.Entry(row1, font=FONTS["body"], width=25,
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(side="left", padx=8, ipady=4)

        tk.Label(row1, text="اسم المستخدم:", font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left", padx=(20, 0))
        user_entry = tk.Entry(row1, font=FONTS["body"], width=25,
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        user_entry.pack(side="left", padx=8, ipady=4)

        # Row 2: Password + Role
        row2 = tk.Frame(form, bg=COLORS["bg_card"])
        row2.pack(fill="x", pady=3)

        tk.Label(row2, text="كلمة المرور:", font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left")
        pass_entry = tk.Entry(row2, font=FONTS["body"], width=25, show="*",
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        pass_entry.pack(side="left", padx=8, ipady=4)

        tk.Label(row2, text="الدور:", font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left", padx=(20, 0))
        role_var = tk.StringVar(value="cashier")
        role_frame = tk.Frame(row2, bg=COLORS["bg_card"])
        role_frame.pack(side="left", padx=8)
        tk.Radiobutton(role_frame, text="كاشير", variable=role_var, value="cashier",
                       font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left", padx=5)
        tk.Radiobutton(role_frame, text="أدمن", variable=role_var, value="admin",
                       font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left", padx=5)

        def save_user():
            full_name = name_entry.get().strip()
            username = user_entry.get().strip()
            password = pass_entry.get().strip()
            role = role_var.get()

            if not all([full_name, username, password]):
                show_error("خطأ", "يرجى ملء جميع الحقول")
                return

            if len(password) < 4:
                show_error("خطأ", "كلمة المرور يجب أن تكون 4 أحرف على الأقل")
                return

            try:
                execute_query(
                    "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                    (username, hash_password(password), role, full_name)
                )
                show_info("نجاح", f"تم إضافة المستخدم {full_name} بنجاح!")
                name_entry.delete(0, tk.END)
                user_entry.delete(0, tk.END)
                pass_entry.delete(0, tk.END)
                _refresh_users()
            except Exception:
                show_error("خطأ", "اسم المستخدم موجود بالفعل!")

        btn_frame = tk.Frame(form, bg=COLORS["bg_card"])
        btn_frame.pack(fill="x", pady=8)
        create_styled_button(btn_frame, "إضافة المستخدم", save_user,
                             color="success", width=18).pack()

        # -- Users list --
        list_card = tk.Frame(content, bg=COLORS["bg_card"],
                             highlightbackground=COLORS["border_light"],
                             highlightthickness=1)
        list_card.pack(fill="both", expand=True)

        list_header = tk.Frame(list_card, bg=COLORS["info"], height=36)
        list_header.pack(fill="x")
        list_header.pack_propagate(False)
        tk.Label(list_header, text="المستخدمين المسجلين",
                 font=FONTS["body_bold"], bg=COLORS["info"],
                 fg=COLORS["text_light"]).pack(expand=True)

        from tkinter import ttk
        columns = ("id", "name", "username", "role", "created")
        users_tree = ttk.Treeview(
            list_card, columns=columns, show="headings",
            height=10, selectmode="browse"
        )
        users_tree.heading("id", text="#")
        users_tree.heading("name", text="الاسم")
        users_tree.heading("username", text="المستخدم")
        users_tree.heading("role", text="الدور")
        users_tree.heading("created", text="تاريخ الإنشاء")

        users_tree.column("id", width=40, anchor="center")
        users_tree.column("name", width=150, anchor="center")
        users_tree.column("username", width=120, anchor="center")
        users_tree.column("role", width=80, anchor="center")
        users_tree.column("created", width=150, anchor="center")

        users_tree.pack(fill="both", expand=True, padx=5, pady=5)

        def _refresh_users():
            for item in users_tree.get_children():
                users_tree.delete(item)
            users = execute_query(
                "SELECT id, full_name, username, role, created_at FROM users ORDER BY id",
                fetch=True
            )
            for u in users:
                role_text = "مدير" if u["role"] == "admin" else "كاشير"
                users_tree.insert("", "end", values=(
                    u["id"], u["full_name"], u["username"],
                    role_text, u["created_at"] or "-"
                ))

        _refresh_users()

    # ==================================================
    #  POS Event Handlers
    # ==================================================

    def _on_table_click(self, table_id):
        """Handle table click in POS view."""
        self.order_panel.start_order(table_id)
        self.tables_panel.refresh()

    def _on_menu_item_click(self, menu_item_id):
        """Handle menu item click in POS view."""
        self.order_panel.add_item(menu_item_id)
        self.menu_panel.refresh()

    def _on_order_complete(self):
        """Handle order completion/cancellation in POS view."""
        self.tables_panel.refresh()
        self.tables_panel.clear_selection()
        self.menu_panel.refresh()

    # ==================================================
    #  App Lifecycle
    # ==================================================

    def _logout(self):
        """Log out and return to login screen."""
        if ask_confirm("تسجيل الخروج", "هل تريد تسجيل الخروج؟"):
            for widget in self.root.winfo_children():
                widget.destroy()
            self.root.withdraw()
            self.user = None
            self.active_view = None
            self.nav_buttons.clear()
            self._show_login()

    def _on_closing(self):
        """Handle window close."""
        if ask_confirm("إغلاق", "هل تريد إغلاق النظام؟"):
            self.root.quit()
            self.root.destroy()

    def run(self):
        """Start the application."""
        self.root.mainloop()


# ====== Entry Point ======
if __name__ == "__main__":
    app = CafeteriaApp()
    app.run()
