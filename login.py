"""
==============================================
  Login System - Modern Design
==============================================
ARCHITECTURE CHANGES:
- Modern card-based centered login form
- Enhanced visual styling with accent colors
- Input validation with user-friendly feedback
- Uses context manager for DB access
"""

import tkinter as tk
from database import get_db, hash_password
from ui_utils import (
    COLORS, FONTS, center_window,
    create_label_entry, create_styled_button,
    show_error
)


class LoginWindow:
    """Modern login window with centered card design."""

    def __init__(self, root, on_login_success):
        self.root = root
        self.on_login_success = on_login_success

        self.root.title("نظام إدارة الكافتيريا - تسجيل الدخول")
        self.root.configure(bg=COLORS["bg_main"])
        self.root.resizable(False, False)
        center_window(self.root, 480, 520)

        self._build_ui()

    def _build_ui(self):
        """Build the modern login interface."""
        # ====== Outer background ======
        bg_frame = tk.Frame(self.root, bg=COLORS["bg_main"])
        bg_frame.place(relwidth=1, relheight=1)

        # ====== Centered card ======
        card = tk.Frame(bg_frame, bg=COLORS["bg_card"],
                        highlightbackground=COLORS["border_light"], highlightthickness=1)
        card.place(relx=0.5, rely=0.5, anchor="center", width=400, height=440)

        # ====== Header with accent gradient ======
        header = tk.Frame(card, bg=COLORS["accent"], height=90)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="نظام الكافتيريا",
            font=FONTS["header"], bg=COLORS["accent"], fg=COLORS["text_light"]
        ).pack(expand=True)

        # ====== Form area ======
        form = tk.Frame(card, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, pady=15)

        tk.Label(
            form, text="تسجيل الدخول",
            font=FONTS["subtitle"], bg=COLORS["bg_card"], fg=COLORS["text_dark"]
        ).pack(pady=(8, 15))

        # Username field
        self.username_entry = create_label_entry(form, "اسم المستخدم:", bg=COLORS["bg_card"])

        # Password field
        self.password_entry = create_label_entry(form, "كلمة المرور:", show="*", bg=COLORS["bg_card"])

        # Enter key bindings
        self.password_entry.bind("<Return>", lambda e: self._login())
        self.username_entry.bind("<Return>", lambda e: self.password_entry.focus())

        # ====== Login button ======
        btn_frame = tk.Frame(form, bg=COLORS["bg_card"])
        btn_frame.pack(pady=20)

        login_btn = create_styled_button(
            btn_frame, "تسجيل الدخول",
            self._login, color="accent", width=22
        )
        login_btn.pack(ipady=4)

        # ====== Default credentials info ======
        info_frame = tk.Frame(card, bg=COLORS["bg_main"])
        info_frame.pack(fill="x", side="bottom")

        tk.Label(
            info_frame,
            text="admin / admin123   |   cashier / cash123",
            font=FONTS["small"], bg=COLORS["bg_main"], fg=COLORS["text_muted"]
        ).pack(pady=8)

        # Focus username
        self.username_entry.focus()

    def _login(self):
        """Validate credentials and log in."""
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()

        if not username or not password:
            show_error("خطأ", "يرجى إدخال اسم المستخدم وكلمة المرور")
            return

        # Query user with context manager
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, username, role, full_name FROM users WHERE username=? AND password=?",
                (username, hash_password(password))
            )
            user = cursor.fetchone()

        if user:
            user_data = {
                "id": user["id"],
                "username": user["username"],
                "role": user["role"],
                "full_name": user["full_name"]
            }
            self.on_login_success(user_data)
        else:
            show_error("خطأ", "اسم المستخدم أو كلمة المرور غير صحيحة!")
            self.password_entry.delete(0, tk.END)
