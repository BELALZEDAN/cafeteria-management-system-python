"""
==============================================
  UI Utilities - Modern Theme & Components
==============================================
ARCHITECTURE CHANGE:
- Modern color palette: Deep Charcoal + Warm Orange + Soft Blues
- TTK theme configuration for consistent modern look
- Reusable card, sidebar, and stat components
- Hover effect system for interactive elements
- All UI constants centralized here
"""

import tkinter as tk
from tkinter import ttk, messagebox
from i18n import t, text_anchor as _text_anchor, text_side as _text_side


# ====== Modern Color Palette ======
# Deep Charcoal base with Warm Orange accent and Soft Blue info
COLORS = {
    # -- Sidebar & Navigation --
    "sidebar_bg": "#1e272e",        # Deep charcoal sidebar
    "sidebar_hover": "#2d3436",     # Sidebar item hover
    "sidebar_active": "#e17055",    # Active nav item accent (warm orange)

    # -- Primary Palette --
    "primary": "#2d3436",           # Deep charcoal - headers
    "primary_light": "#636e72",     # Lighter charcoal
    "accent": "#e17055",            # Warm orange - primary actions
    "accent_hover": "#d35400",      # Darker orange on hover
    "info": "#0984e3",              # Soft blue - info/links
    "info_light": "#74b9ff",        # Light blue

    # -- Status Colors --
    "success": "#00b894",           # Teal green - available/success
    "success_light": "#55efc4",     # Light green
    "danger": "#d63031",            # Red - occupied/error
    "danger_light": "#ff7675",      # Light red
    "warning": "#fdcb6e",           # Yellow-orange - warnings
    "warning_dark": "#f39c12",      # Darker warning

    # -- Backgrounds --
    "bg_main": "#dfe6e9",           # Light blue-gray main bg
    "bg_card": "#ffffff",           # White cards
    "bg_input": "#f5f6fa",          # Light input bg
    "bg_hover": "#e8ecef",          # Hover bg for rows

    # -- Text --
    "text_dark": "#2d3436",         # Primary text
    "text_light": "#ffffff",        # Light text (on dark bg)
    "text_muted": "#636e72",        # Secondary/muted text
    "text_accent": "#e17055",       # Accent colored text

    # -- Borders & Dividers --
    "border": "#b2bec3",            # Standard border
    "border_light": "#dfe6e9",      # Light border
    "divider": "#b2bec3",           # Section dividers

    # -- Table Rows --
    "row_even": "#f8f9fa",          # Even row
    "row_odd": "#ffffff",           # Odd row
    "row_hover": "#e8ecef",         # Row hover

    # -- Table Map Colors --
    "table_available": "#00b894",   # Green - free table
    "table_occupied": "#d63031",    # Red - occupied table
    "table_selected": "#0984e3",    # Blue - currently selected
}

# ====== Font Definitions ======
FONTS = {
    "title": ("Segoe UI", 20, "bold"),
    "header": ("Segoe UI", 18, "bold"),
    "subtitle": ("Segoe UI", 14, "bold"),
    "body": ("Segoe UI", 11),
    "body_bold": ("Segoe UI", 11, "bold"),
    "small": ("Segoe UI", 9),
    "small_bold": ("Segoe UI", 9, "bold"),
    "button": ("Segoe UI", 11, "bold"),
    "big_button": ("Segoe UI", 13, "bold"),
    "table_num": ("Segoe UI", 14, "bold"),
    "price": ("Segoe UI", 16, "bold"),
    "stat_value": ("Segoe UI", 22, "bold"),
    "nav_item": ("Segoe UI", 12),
    "nav_item_bold": ("Segoe UI", 12, "bold"),
    "sidebar_title": ("Segoe UI", 16, "bold"),
}

# ====== Dimension Constants ======
SIDEBAR_WIDTH = 200
TOP_BAR_HEIGHT = 0  # No longer using top bar (sidebar replaces it)


def setup_ttk_theme():
    """
    Configure ttk Style for a modern appearance.
    Uses the 'clam' theme as base, then overrides with our palette.
    Called once at app startup.
    """
    style = ttk.Style()
    style.theme_use("clam")

    # -- Treeview (tables, lists) --
    style.configure(
        "Treeview",
        font=FONTS["body"],
        rowheight=34,
        background=COLORS["bg_card"],
        foreground=COLORS["text_dark"],
        fieldbackground=COLORS["bg_card"],
        borderwidth=0,
    )
    style.configure(
        "Treeview.Heading",
        font=FONTS["body_bold"],
        background=COLORS["primary"],
        foreground=COLORS["text_light"],
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "Treeview.Heading",
        background=[("active", COLORS["primary_light"])],
    )
    style.map(
        "Treeview",
        background=[("selected", COLORS["info"])],
        foreground=[("selected", COLORS["text_light"])],
    )

    # -- Scrollbar --
    style.configure(
        "Vertical.TScrollbar",
        background=COLORS["border"],
        troughcolor=COLORS["bg_main"],
        borderwidth=0,
        arrowsize=14,
    )

    # -- Combobox --
    style.configure(
        "TCombobox",
        font=FONTS["body"],
        fieldbackground=COLORS["bg_input"],
        borderwidth=1,
    )

    # -- Notebook (tabs) --
    style.configure(
        "TNotebook",
        background=COLORS["bg_main"],
        borderwidth=0,
    )
    style.configure(
        "TNotebook.Tab",
        font=FONTS["body_bold"],
        padding=[12, 6],
        background=COLORS["bg_main"],
        foreground=COLORS["text_dark"],
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", COLORS["accent"]), ("active", COLORS["bg_hover"])],
        foreground=[("selected", COLORS["text_light"])],
    )

    # Row color tags for treeview
    style.configure("paid.Treeview", background="#d5f5e3")
    style.configure("cancelled.Treeview", background="#fadbd8")


# ==================================================
#  Reusable Widget Factory Functions
# ==================================================

def create_styled_button(parent, text, command, color="accent", width=15,
                         font_key="button", height=None):
    """
    Create a flat, modern button with hover effects.
    color: key from COLORS dict (e.g. 'accent', 'success', 'danger', 'info', 'primary')
    """
    bg = COLORS.get(color, COLORS["accent"])

    # Determine hover color
    hover_map = {
        "accent": COLORS["accent_hover"],
        "success": "#00a381",
        "danger": "#c0392b",
        "info": "#0773c5",
        "primary": COLORS["primary_light"],
        "warning": COLORS["warning_dark"],
        "secondary": COLORS["primary"],
        "primary_light": COLORS["primary"],
    }
    hover_bg = hover_map.get(color, COLORS["accent_hover"])

    btn = tk.Button(
        parent, text=text, command=command,
        font=FONTS[font_key],
        bg=bg, fg=COLORS["text_light"],
        activebackground=hover_bg,
        activeforeground=COLORS["text_light"],
        relief="flat", cursor="hand2",
        width=width, pady=6, bd=0,
        highlightthickness=0,
    )

    # Hover effect
    btn.bind("<Enter>", lambda e: btn.config(bg=hover_bg))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))

    return btn


def create_icon_button(parent, text, command, bg_color, hover_color=None, size="normal"):
    """Create a compact icon-style button (for toolbars)."""
    font = FONTS["body_bold"] if size == "normal" else FONTS["small_bold"]
    padx = 10 if size == "normal" else 6
    pady = 4 if size == "normal" else 2
    hover = hover_color or COLORS["accent_hover"]

    btn = tk.Button(
        parent, text=text, command=command,
        font=font, bg=bg_color, fg=COLORS["text_light"],
        activebackground=hover, activeforeground=COLORS["text_light"],
        relief="flat", cursor="hand2", bd=0,
        padx=padx, pady=pady, highlightthickness=0,
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=hover))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg_color))
    return btn


def create_label_entry(parent, label_text, show=None, width=30, bg=None):
    """Create a labeled input field with modern styling."""
    bg = bg or COLORS["bg_card"]
    frame = tk.Frame(parent, bg=bg)
    frame.pack(fill="x", padx=20, pady=6)

    tk.Label(
        frame, text=label_text, font=FONTS["body_bold"],
        bg=bg, fg=COLORS["text_dark"], anchor="w"
    ).pack(fill="x")

    entry = tk.Entry(
        frame, font=FONTS["body"], width=width,
        relief="solid", bd=1, show=show,
        bg=COLORS["bg_input"],
        insertbackground=COLORS["text_dark"],
        selectbackground=COLORS["info"],
        selectforeground=COLORS["text_light"],
    )
    entry.pack(fill="x", pady=(4, 0), ipady=7)

    return entry


def create_stat_card(parent, title, value, color, icon=""):
    """
    Create a modern stat card with colored top border and subtle shadow.
    Returns the wrapper frame (with .value_label attribute for updating).
    """
    # Shadow wrapper for elevation effect
    wrapper = tk.Frame(parent, bg=COLORS["border_light"])

    card = tk.Frame(wrapper, bg=COLORS["bg_card"], relief="flat", bd=0,
                    highlightbackground=COLORS["border_light"], highlightthickness=1)
    card.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))

    # Colored accent bar at top
    accent_bar = tk.Frame(card, bg=color, height=5)
    accent_bar.pack(fill="x", side="top")

    # Content area
    content = tk.Frame(card, bg=COLORS["bg_card"])
    content.pack(fill="both", expand=True, padx=16, pady=12)

    # Title
    title_text = f"{icon} {title}" if icon else title
    tk.Label(
        content, text=title_text, font=FONTS["small"],
        bg=COLORS["bg_card"], fg=COLORS["text_muted"], anchor="w"
    ).pack(fill="x")

    # Value
    value_label = tk.Label(
        content, text=str(value), font=FONTS["stat_value"],
        bg=COLORS["bg_card"], fg=color, anchor="w"
    )
    value_label.pack(fill="x", pady=(2, 0))

    wrapper.value_label = value_label
    return wrapper


def create_section_header(parent, title, bg=None):
    """Create a section header with accent left border."""
    bg = bg or COLORS["bg_main"]
    frame = tk.Frame(parent, bg=bg)
    frame.pack(fill="x", padx=0, pady=(10, 5))

    # Accent bar
    tk.Frame(frame, bg=COLORS["accent"], width=4).pack(side="left", fill="y", padx=(0, 10))

    tk.Label(
        frame, text=title, font=FONTS["subtitle"],
        bg=bg, fg=COLORS["text_dark"], anchor="w"
    ).pack(side="left", fill="x")

    return frame


def create_scrollable_frame(parent, bg=None):
    """
    Create a scrollable frame using Canvas.
    Returns (canvas, scroll_frame) - pack items into scroll_frame.
    """
    bg = bg or COLORS["bg_card"]

    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0, bd=0)
    scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    scroll_frame = tk.Frame(canvas, bg=bg)

    scroll_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )

    canvas_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    # Make scroll_frame fill canvas width
    def _on_canvas_configure(event):
        canvas.itemconfig(canvas_window, width=event.width)
    canvas.bind("<Configure>", _on_canvas_configure)

    canvas.configure(yscrollcommand=scrollbar.set)

    # Mouse wheel scrolling
    def _on_mousewheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", _on_mousewheel))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))

    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

    return canvas, scroll_frame


# ==================================================
#  Message Dialogs
# ==================================================

def show_info(title, message):
    messagebox.showinfo(title, message)

def show_error(title, message):
    messagebox.showerror(title, message)

def show_warning(title, message):
    messagebox.showwarning(title, message)

def ask_confirm(title, message):
    return messagebox.askyesno(title, message)


# ==================================================
#  Window Helpers
# ==================================================

def center_window(window, width, height):
    """Center a window on screen."""
    screen_w = window.winfo_screenwidth()
    screen_h = window.winfo_screenheight()
    x = (screen_w - width) // 2
    y = (screen_h - height) // 2
    window.geometry(f"{width}x{height}+{x}+{y}")


# ==================================================
#  Bidi Layout Helpers
# ==================================================

def get_text_anchor():
    """Get text anchor based on current language direction."""
    return _text_anchor()


def get_layout_side():
    """Get pack side for text elements based on current language."""
    return _text_side()
