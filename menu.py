"""
==============================================
  Menu Management - Bilingual Cards & Search
==============================================
"""

import tkinter as tk
from tkinter import ttk
from database import execute_query, validate_price, validate_not_empty
from i18n import t, get_lang
from ui_utils import (
    COLORS, FONTS, show_error, show_info,
    ask_confirm, create_styled_button, create_scrollable_frame,
    center_window
)


class MenuPanel:
    """Menu display and management panel with bilingual support."""

    def __init__(self, parent, on_item_click, user_role="cashier"):
        self.parent = parent
        self.on_item_click = on_item_click
        self.user_role = user_role
        self.current_category = None
        self.selected_item_id = None
        self.search_var = None
        self.cat_buttons = {}

        self._build_ui()

    def _build_ui(self):
        """Build the menu panel UI."""
        # ====== Search bar ======
        search_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        search_frame.pack(fill="x", padx=8, pady=(8, 4))

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *args: self._on_search())

        search_entry = tk.Entry(
            search_frame, textvariable=self.search_var,
            font=FONTS["body"], bg=COLORS["bg_input"],
            relief="solid", bd=1,
            insertbackground=COLORS["text_dark"],
        )
        search_entry.pack(fill="x", ipady=6)
        search_entry.insert(0, "")

        placeholder = t("search_placeholder")
        search_entry.insert(0, placeholder)
        search_entry.config(fg=COLORS["text_muted"])
        self._search_placeholder = placeholder

        def on_focus_in(e):
            if search_entry.get() == self._search_placeholder:
                search_entry.delete(0, tk.END)
                search_entry.config(fg=COLORS["text_dark"])

        def on_focus_out(e):
            if not search_entry.get():
                search_entry.insert(0, self._search_placeholder)
                search_entry.config(fg=COLORS["text_muted"])

        search_entry.bind("<FocusIn>", on_focus_in)
        search_entry.bind("<FocusOut>", on_focus_out)

        # ====== Category tabs ======
        cat_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
        cat_frame.pack(fill="x", padx=8, pady=4)

        self.categories = execute_query(
            "SELECT * FROM categories ORDER BY id", fetch=True
        )

        lang = get_lang()
        cat_colors = [COLORS["danger"], COLORS["success"], COLORS["info"]]
        for idx, cat in enumerate(self.categories):
            color = cat_colors[idx % len(cat_colors)]
            display_name = cat["name"] if lang == "en" else cat["name_ar"]
            btn = tk.Button(
                cat_frame, text=display_name,
                font=FONTS["body_bold"], bg=color, fg=COLORS["text_light"],
                relief="flat", cursor="hand2", pady=6, bd=0,
                highlightthickness=0,
                command=lambda c=cat["id"]: self._show_category(c)
            )
            btn.pack(side="left", fill="x", expand=True, padx=2)
            self.cat_buttons[cat["id"]] = (btn, color)

        # ====== Admin controls ======
        if self.user_role == "admin":
            admin_frame = tk.Frame(self.parent, bg=COLORS["bg_card"])
            admin_frame.pack(fill="x", padx=8, pady=2)

            create_styled_button(
                admin_frame, t("add_item_btn"), self._show_add_dialog,
                color="accent", width=8, font_key="small_bold"
            ).pack(side="left", padx=2, pady=2)

            create_styled_button(
                admin_frame, t("edit_item_btn"), self._show_edit_dialog,
                color="info", width=7, font_key="small_bold"
            ).pack(side="left", padx=2, pady=2)

            create_styled_button(
                admin_frame, t("delete_item_btn"), self._delete_item,
                color="danger", width=7, font_key="small_bold"
            ).pack(side="left", padx=2, pady=2)

        # ====== Items list container ======
        self.items_container = tk.Frame(self.parent, bg=COLORS["bg_card"])
        self.items_container.pack(fill="both", expand=True, padx=8, pady=4)

        if self.categories:
            self._show_category(self.categories[0]["id"])

    def _update_cat_tabs(self, active_id):
        for cat_id, (btn, original_color) in self.cat_buttons.items():
            if cat_id == active_id:
                btn.config(bg=COLORS["primary"], relief="sunken")
            else:
                btn.config(bg=original_color, relief="flat")

    def _show_category(self, category_id):
        self.current_category = category_id
        self._update_cat_tabs(category_id)
        self._load_items()

    def _on_search(self):
        self._load_items()

    def _load_items(self, search_text=None):
        """Load and display menu items."""
        for widget in self.items_container.winfo_children():
            widget.destroy()

        if search_text is None and self.search_var:
            search_text = self.search_var.get().strip()
            if search_text == self._search_placeholder:
                search_text = ""

        lang = get_lang()
        name_col = "m.name_en" if lang == "en" else "m.name"
        currency = t("currency")

        if search_text:
            items = execute_query(
                f"""SELECT m.*, i.quantity as stock, {name_col} as display_name
                   FROM menu m
                   LEFT JOIN inventory i ON m.id = i.menu_item_id
                   WHERE m.is_available = 1 AND (m.name LIKE ? OR m.name_en LIKE ?)
                   ORDER BY m.name""",
                (f"%{search_text}%", f"%{search_text}%"), fetch=True
            )
        else:
            if not self.current_category:
                return
            items = execute_query(
                f"""SELECT m.*, i.quantity as stock, {name_col} as display_name
                   FROM menu m
                   LEFT JOIN inventory i ON m.id = i.menu_item_id
                   WHERE m.category_id = ? AND m.is_available = 1
                   ORDER BY m.name""",
                (self.current_category,), fetch=True
            )

        if not items:
            tk.Label(
                self.items_container, text=t("no_items"),
                font=FONTS["body"], bg=COLORS["bg_card"], fg=COLORS["text_muted"]
            ).pack(expand=True, pady=20)
            return

        canvas, scroll_frame = create_scrollable_frame(
            self.items_container, bg=COLORS["bg_card"]
        )

        self.selected_item_id = getattr(self, 'selected_item_id', None)

        for idx, item in enumerate(items):
            bg = COLORS["row_even"] if idx % 2 == 0 else COLORS["row_odd"]
            stock = item["stock"] if item["stock"] is not None else 0

            if stock <= 0:
                stock_bg = COLORS["danger"]
                stock_text = t("depleted")
            elif stock <= 5:
                stock_bg = COLORS["warning_dark"]
                stock_text = str(stock)
            else:
                stock_bg = COLORS["success"]
                stock_text = str(stock)

            is_selected = (item["id"] == self.selected_item_id)
            if is_selected:
                bg = COLORS["info_light"]

            item_frame = tk.Frame(scroll_frame, bg=bg, cursor="hand2")
            item_frame.pack(fill="x", padx=2, pady=1)

            display_name = item["display_name"] or item["name"]
            name_label = tk.Label(
                item_frame, text=display_name,
                font=FONTS["body_bold"], bg=bg, fg=COLORS["text_dark"],
                anchor="w", width=13
            )
            name_label.pack(side="left", padx=(8, 4), pady=7)

            price_label = tk.Label(
                item_frame, text=f"{item['price']:.0f} {currency}",
                font=FONTS["body"], bg=bg, fg=COLORS["text_accent"]
            )
            price_label.pack(side="left", padx=4)

            badge = tk.Label(
                item_frame, text=stock_text,
                font=FONTS["small_bold"], bg=stock_bg, fg=COLORS["text_light"],
                padx=6, pady=1
            )
            badge.pack(side="right", padx=8, pady=4)

            item_id = item["id"]
            hover_bg = COLORS["bg_hover"]
            for w in [item_frame, name_label, price_label]:
                w.bind("<Button-1>", lambda e, iid=item_id: self._on_click(iid))
                w.bind("<Double-1>", lambda e, iid=item_id: self._select_item(iid))
                if not is_selected:
                    w.bind("<Enter>", lambda e, f=item_frame, n=name_label, p=price_label, h=hover_bg: (
                        f.config(bg=h), n.config(bg=h), p.config(bg=h)
                    ))
                    w.bind("<Leave>", lambda e, f=item_frame, n=name_label, p=price_label, o=bg: (
                        f.config(bg=o), n.config(bg=o), p.config(bg=o)
                    ))

    def _on_click(self, item_id):
        self.selected_item_id = item_id
        self.on_item_click(item_id)

    def _select_item(self, item_id):
        self.selected_item_id = item_id
        self._load_items()

    def _show_add_dialog(self):
        self._show_item_dialog(t("add_item_title"))

    def _show_edit_dialog(self):
        if not self.selected_item_id:
            show_error(t("warning"), t("select_item_edit"))
            return
        item = execute_query(
            "SELECT * FROM menu WHERE id=?",
            (self.selected_item_id,), fetchone=True
        )
        if item:
            self._show_item_dialog(t("edit_item_title"), item)

    def _show_item_dialog(self, title, item=None):
        """Dialog for adding/editing a menu item."""
        dialog = tk.Toplevel(self.parent)
        dialog.title(title)
        dialog.resizable(False, False)
        dialog.configure(bg=COLORS["bg_card"])
        center_window(dialog, 380, 420)
        dialog.grab_set()

        header = tk.Frame(dialog, bg=COLORS["accent"], height=50)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=title, font=FONTS["subtitle"],
                 bg=COLORS["accent"], fg=COLORS["text_light"]).pack(expand=True)

        form = tk.Frame(dialog, bg=COLORS["bg_card"])
        form.pack(fill="both", expand=True, pady=10)

        # Name (Arabic)
        tk.Label(form, text=t("item_name"), font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(anchor="w", padx=25)
        name_entry = tk.Entry(form, font=FONTS["body"], width=30,
                              bg=COLORS["bg_input"], relief="solid", bd=1)
        name_entry.pack(padx=25, pady=4, ipady=4)

        # Name English
        tk.Label(form, text=t("item_name_en"), font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(anchor="w", padx=25)
        name_en_entry = tk.Entry(form, font=FONTS["body"], width=30,
                                  bg=COLORS["bg_input"], relief="solid", bd=1)
        name_en_entry.pack(padx=25, pady=4, ipady=4)

        # Price
        tk.Label(form, text=t("item_price"), font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(anchor="w", padx=25)
        price_entry = tk.Entry(form, font=FONTS["body"], width=30,
                               bg=COLORS["bg_input"], relief="solid", bd=1)
        price_entry.pack(padx=25, pady=4, ipady=4)

        # Category
        tk.Label(form, text=t("item_category"), font=FONTS["body"],
                 bg=COLORS["bg_card"]).pack(anchor="w", padx=25)
        cat_var = tk.StringVar()
        cat_combo = ttk.Combobox(form, textvariable=cat_var, font=FONTS["body"],
                                 state="readonly", width=28)
        lang = get_lang()
        cat_names = {cat["id"]: (cat["name"] if lang == "en" else cat["name_ar"]) for cat in self.categories}
        cat_combo["values"] = list(cat_names.values())
        cat_combo.pack(padx=25, pady=4)

        if item:
            name_entry.insert(0, item["name"])
            try:
                name_en_entry.insert(0, item["name_en"] or "")
            except (KeyError, IndexError):
                pass
            price_entry.insert(0, str(item["price"]))
            if item["category_id"] in cat_names:
                cat_combo.set(cat_names[item["category_id"]])

        save_btn = create_styled_button(form, t("save"), lambda: None, color="success", width=18)
        save_btn.pack(pady=15)

        def save():
            save_btn.config(state="disabled")
            name = name_entry.get().strip()
            name_en = name_en_entry.get().strip()
            price_text = price_entry.get().strip()
            cat_name = cat_var.get()

            valid, msg = validate_not_empty(name=name, price=price_text, category=cat_name)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(msg))
                return

            valid, result = validate_price(price_text)
            if not valid:
                save_btn.config(state="normal")
                show_error(t("error"), t(result))
                return
            price = result

            cat_id = None
            for cid, cname in cat_names.items():
                if cname == cat_name:
                    cat_id = cid
                    break

            if item:
                execute_query(
                    "UPDATE menu SET name=?, name_en=?, price=?, category_id=? WHERE id=?",
                    (name, name_en, price, cat_id, item["id"])
                )
                show_info(t("success"), t("item_updated"))
            else:
                new_id = execute_query(
                    "INSERT INTO menu (name, name_en, price, category_id) VALUES (?, ?, ?, ?)",
                    (name, name_en, price, cat_id)
                )
                execute_query(
                    "INSERT INTO inventory (menu_item_id, quantity) VALUES (?, ?)",
                    (new_id, 0)
                )
                show_info(t("success"), t("item_added"))

            dialog.destroy()
            self._show_category(self.current_category)

        save_btn.config(command=save)

    def _delete_item(self):
        if not self.selected_item_id:
            show_error(t("warning"), t("select_item_delete"))
            return

        if ask_confirm(t("confirm_delete"), t("confirm_delete_item")):
            execute_query(
                "UPDATE menu SET is_available=0 WHERE id=?",
                (self.selected_item_id,)
            )
            show_info(t("success"), t("item_deleted"))
            self.selected_item_id = None
            self._show_category(self.current_category)

    def refresh(self):
        if self.current_category:
            self._show_category(self.current_category)
