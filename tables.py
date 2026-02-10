"""
==============================================
  Tables Management - Bilingual Interactive Map
==============================================
"""

import tkinter as tk
from database import execute_query
from i18n import t
from ui_utils import COLORS, FONTS, create_scrollable_frame


class TablesPanel:
    """Interactive table map panel showing 30 tables in a grid."""

    def __init__(self, parent, on_table_click):
        self.parent = parent
        self.on_table_click = on_table_click
        self.table_widgets = {}
        self.selected_table_id = None

        self._build_ui()

    def _build_ui(self):
        """Build scrollable table grid."""
        self.canvas, self.grid_frame = create_scrollable_frame(
            self.parent, bg=COLORS["bg_card"]
        )
        self.refresh()

    def refresh(self):
        """Reload all tables from database and rebuild the grid."""
        for widget in self.grid_frame.winfo_children():
            widget.destroy()
        self.table_widgets.clear()

        tables = execute_query(
            "SELECT id, table_number, status, current_order_id FROM tables_info ORDER BY table_number",
            fetch=True
        )

        columns = 5
        for idx, table in enumerate(tables):
            row = idx // columns
            col = idx % columns

            is_selected = (table["id"] == self.selected_table_id)
            is_occupied = (table["status"] == "occupied")

            if is_selected:
                bg = COLORS["table_selected"]
                border_color = COLORS["info"]
            elif is_occupied:
                bg = COLORS["table_occupied"]
                border_color = COLORS["danger"]
            else:
                bg = COLORS["table_available"]
                border_color = COLORS["success"]

            card = tk.Frame(
                self.grid_frame, bg=bg,
                highlightbackground=border_color, highlightthickness=2,
                cursor="hand2"
            )
            card.grid(row=row, column=col, padx=5, pady=5, sticky="nsew")

            num_label = tk.Label(
                card, text=f"{table['table_number']}",
                font=FONTS["table_num"], bg=bg, fg=COLORS["text_light"]
            )
            num_label.pack(padx=10, pady=(10, 2))

            if is_occupied:
                order_id = table["current_order_id"] or ""
                status_text = f"{t('table_occupied')} #{order_id}"
            else:
                status_text = t("table_empty")

            status_label = tk.Label(
                card, text=status_text,
                font=FONTS["small"], bg=bg, fg=COLORS["text_light"]
            )
            status_label.pack(padx=10, pady=(0, 8))

            hover_bg = COLORS["table_selected"] if not is_selected else bg
            for widget in [card, num_label, status_label]:
                widget.bind("<Enter>", lambda e, c=card, nl=num_label, sl=status_label, hb=hover_bg: (
                    c.config(bg=hb), nl.config(bg=hb), sl.config(bg=hb)
                ))
                widget.bind("<Leave>", lambda e, c=card, nl=num_label, sl=status_label, ob=bg: (
                    c.config(bg=ob), nl.config(bg=ob), sl.config(bg=ob)
                ))

            table_id = table["id"]
            for widget in [card, num_label, status_label]:
                widget.bind("<Button-1>", lambda e, tid=table_id: self._on_click(tid))

            self.table_widgets[table_id] = card

        for c in range(columns):
            self.grid_frame.columnconfigure(c, weight=1)

    def _on_click(self, table_id):
        self.selected_table_id = table_id
        self.on_table_click(table_id)
        self.refresh()

    def get_table_info(self, table_id):
        return execute_query(
            "SELECT * FROM tables_info WHERE id=?",
            (table_id,), fetchone=True
        )

    def set_table_occupied(self, table_id, order_id):
        execute_query(
            "UPDATE tables_info SET status='occupied', current_order_id=? WHERE id=?",
            (order_id, table_id)
        )
        self.refresh()

    def set_table_available(self, table_id):
        execute_query(
            "UPDATE tables_info SET status='available', current_order_id=NULL WHERE id=?",
            (table_id,)
        )
        self.refresh()

    def clear_selection(self):
        self.selected_table_id = None
        self.refresh()
