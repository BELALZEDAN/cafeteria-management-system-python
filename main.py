"""
==============================================
  Main Application - Bilingual ERP Navigation
==============================================
ARCHITECTURE CHANGES:
- Sidebar-based navigation with language toggle
- 9 views: Dashboard, POS, Inventory, Reports, Users + 4 ERP modules
- ERP modules (Invoicing, Payroll, Maintenance, Hospitality) are admin-only
- All strings via i18n t() calls
- Language toggle rebuilds entire UI while preserving login state
"""

import tkinter as tk
from database import initialize_database, execute_query, hash_password
from i18n import t, toggle_lang, get_lang
from login import LoginWindow
from dashboard import DashboardView
from tables import TablesPanel
from menu import MenuPanel
from orders import OrderPanel
from inventory import InventoryView
from reports import ReportsView
from invoicing import InvoicingView
from payroll import PayrollView
from maintenance import MaintenanceView
from hospitality import HospitalityView
from ui_utils import (
    COLORS, FONTS, SIDEBAR_WIDTH,
    setup_ttk_theme, center_window,
    ask_confirm, show_info, show_error,
    create_styled_button, create_label_entry
)


class CafeteriaApp:
    """Main application with sidebar navigation and bilingual support."""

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
        self.root.title(t("app_title"))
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
            logo_frame, text=t("cafeteria"),
            font=FONTS["sidebar_title"], bg=COLORS["accent"],
            fg=COLORS["text_light"]
        ).pack(expand=True)

        # ---- Language toggle button ----
        lang_btn = tk.Button(
            self.sidebar, text=t("lang_toggle"),
            font=FONTS["small_bold"], bg=COLORS["primary"],
            fg=COLORS["text_light"], relief="flat", cursor="hand2",
            bd=0, padx=10, pady=4, highlightthickness=0,
            command=self._toggle_language
        )
        lang_btn.pack(fill="x", padx=15, pady=(8, 0))
        lang_btn.bind("<Enter>", lambda e: lang_btn.config(bg=COLORS["primary_light"]))
        lang_btn.bind("<Leave>", lambda e: lang_btn.config(bg=COLORS["primary"]))

        # ---- Divider ----
        tk.Frame(self.sidebar, bg=COLORS["sidebar_hover"], height=1).pack(fill="x", pady=(8, 0))

        # ---- Navigation items ----
        nav_items = [
            ("dashboard", t("nav_dashboard"), self._show_dashboard),
            ("pos", t("nav_pos"), self._show_pos),
        ]

        # Admin-only items
        if self.user["role"] == "admin":
            nav_items.append(("inventory", t("nav_inventory"), self._show_inventory))

        nav_items.append(("reports", t("nav_reports"), self._show_reports))

        if self.user["role"] == "admin":
            nav_items.append(("users", t("nav_users"), self._show_users))
            # ERP modules (admin-only)
            nav_items.append(("invoicing", t("nav_invoicing"), self._show_invoicing))
            nav_items.append(("payroll", t("nav_payroll"), self._show_payroll))
            nav_items.append(("maintenance", t("nav_maintenance"), self._show_maintenance))
            nav_items.append(("hospitality", t("nav_hospitality"), self._show_hospitality))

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
        role_text = t("role_admin") if self.user["role"] == "admin" else t("role_cashier")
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
            bottom, text=t("logout"),
            font=FONTS["small_bold"], bg=COLORS["danger"],
            fg=COLORS["text_light"], relief="flat", cursor="hand2",
            bd=0, padx=15, pady=5, highlightthickness=0,
            command=self._logout
        )
        logout_btn.pack(fill="x", padx=15, pady=(10, 0))
        logout_btn.bind("<Enter>", lambda e: logout_btn.config(bg="#c0392b"))
        logout_btn.bind("<Leave>", lambda e: logout_btn.config(bg=COLORS["danger"]))

    def _toggle_language(self):
        """Toggle language and rebuild the entire UI (user stays logged in)."""
        toggle_lang()
        self.root.title(t("app_title"))
        # Destroy all children and rebuild
        for widget in self.root.winfo_children():
            widget.destroy()
        self.nav_buttons.clear()
        self._build_main_ui()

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
        tk.Label(left_header, text=t("tables_header"), font=FONTS["subtitle"],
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
        tk.Label(center_header, text=t("current_order"), font=FONTS["subtitle"],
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
        tk.Label(right_header, text=t("menu_header"), font=FONTS["subtitle"],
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
            header, text=t("users_header"),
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
        tk.Label(form_header, text=t("add_user_title"),
                 font=FONTS["body_bold"], bg=COLORS["accent"],
                 fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(form_card, bg=COLORS["bg_card"])
        form.pack(fill="x", padx=20, pady=10)

        # Row 1: Name + Username
        row1 = tk.Frame(form, bg=COLORS["bg_card"])
        row1.pack(fill="x", pady=3)

        tk.Label(row1, text=t("full_name"), font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left")
        name_entry = tk.Entry(row1, font=FONTS["body"], width=25,
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(side="left", padx=8, ipady=4)

        tk.Label(row1, text=t("username_label"), font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left", padx=(20, 0))
        user_entry = tk.Entry(row1, font=FONTS["body"], width=25,
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        user_entry.pack(side="left", padx=8, ipady=4)

        # Row 2: Password + Role
        row2 = tk.Frame(form, bg=COLORS["bg_card"])
        row2.pack(fill="x", pady=3)

        tk.Label(row2, text=t("password_label"), font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left")
        pass_entry = tk.Entry(row2, font=FONTS["body"], width=25, show="*",
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        pass_entry.pack(side="left", padx=8, ipady=4)

        tk.Label(row2, text=t("role_label"), font=FONTS["body"],
                 bg=COLORS["bg_card"], width=12, anchor="e").pack(side="left", padx=(20, 0))
        role_var = tk.StringVar(value="cashier")
        role_frame = tk.Frame(row2, bg=COLORS["bg_card"])
        role_frame.pack(side="left", padx=8)
        tk.Radiobutton(role_frame, text=t("role_cashier_short"), variable=role_var, value="cashier",
                       font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left", padx=5)
        tk.Radiobutton(role_frame, text=t("role_admin_short"), variable=role_var, value="admin",
                       font=FONTS["body"], bg=COLORS["bg_card"]).pack(side="left", padx=5)

        def save_user():
            full_name = name_entry.get().strip()
            username = user_entry.get().strip()
            password = pass_entry.get().strip()
            role = role_var.get()

            if not all([full_name, username, password]):
                show_error(t("error"), t("fill_all_fields"))
                return

            if len(password) < 4:
                show_error(t("error"), t("password_min_length"))
                return

            try:
                execute_query(
                    "INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)",
                    (username, hash_password(password), role, full_name)
                )
                show_info(t("success"), t("user_added", name=full_name))
                name_entry.delete(0, tk.END)
                user_entry.delete(0, tk.END)
                pass_entry.delete(0, tk.END)
                _refresh_users()
            except Exception:
                show_error(t("error"), t("username_exists"))

        btn_frame = tk.Frame(form, bg=COLORS["bg_card"])
        btn_frame.pack(fill="x", pady=8)
        create_styled_button(btn_frame, t("add_user_btn"), save_user,
                             color="success", width=18).pack()

        # -- Users list --
        list_card = tk.Frame(content, bg=COLORS["bg_card"],
                             highlightbackground=COLORS["border_light"],
                             highlightthickness=1)
        list_card.pack(fill="both", expand=True)

        list_header = tk.Frame(list_card, bg=COLORS["info"], height=36)
        list_header.pack(fill="x")
        list_header.pack_propagate(False)
        tk.Label(list_header, text=t("registered_users"),
                 font=FONTS["body_bold"], bg=COLORS["info"],
                 fg=COLORS["text_light"]).pack(expand=True)

        from tkinter import ttk
        columns = ("id", "name", "username", "role", "created")
        users_tree = ttk.Treeview(
            list_card, columns=columns, show="headings",
            height=10, selectmode="browse"
        )
        users_tree.heading("id", text=t("col_id"))
        users_tree.heading("name", text=t("col_name"))
        users_tree.heading("username", text=t("col_username"))
        users_tree.heading("role", text=t("col_role"))
        users_tree.heading("created", text=t("col_created"))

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
                role_text = t("role_admin_short") if u["role"] == "admin" else t("role_cashier_short")
                users_tree.insert("", "end", values=(
                    u["id"], u["full_name"], u["username"],
                    role_text, u["created_at"] or "-"
                ))

        _refresh_users()

    # ==================================================
    #  ERP Module Views (admin-only)
    # ==================================================

    def _show_invoicing(self):
        """Show the Invoicing module."""
        self._clear_content()
        self._update_nav_highlight("invoicing")
        frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        frame.pack(fill="both", expand=True)
        InvoicingView(frame, self.user["id"])

    def _show_payroll(self):
        """Show the Payroll module."""
        self._clear_content()
        self._update_nav_highlight("payroll")
        frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        frame.pack(fill="both", expand=True)
        PayrollView(frame, self.user["id"])

    def _show_maintenance(self):
        """Show the Maintenance module."""
        self._clear_content()
        self._update_nav_highlight("maintenance")
        frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        frame.pack(fill="both", expand=True)
        MaintenanceView(frame, self.user["id"])

    def _show_hospitality(self):
        """Show the Hospitality module."""
        self._clear_content()
        self._update_nav_highlight("hospitality")
        frame = tk.Frame(self.content_area, bg=COLORS["bg_main"])
        frame.pack(fill="both", expand=True)
        HospitalityView(frame, self.user["id"])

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
        if ask_confirm(t("logout_title"), t("logout_confirm")):
            for widget in self.root.winfo_children():
                widget.destroy()
            self.root.withdraw()
            self.user = None
            self.active_view = None
            self.nav_buttons.clear()
            self._show_login()

    def _on_closing(self):
        """Handle window close."""
        if ask_confirm(t("close_title"), t("close_confirm")):
            self.root.quit()
            self.root.destroy()

    def run(self):
        """Start the application."""
        self.root.mainloop()


# ====== Entry Point ======
if __name__ == "__main__":
    app = CafeteriaApp()
    app.run()
