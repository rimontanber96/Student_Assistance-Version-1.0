# ui_helpers.py - small reusable pieces: colors, buttons, tables, form dialog.

import sys
import tkinter
from datetime import datetime
from functools import wraps
from tkinter import messagebox, ttk

import customtkinter as ctk
from mysql.connector import Error

from app.core.config import UI_SCALE

COLORS = {
    "bg": "#F3F4F6", "card": "#FFFFFF", "sidebar": "#111827",
    "primary": "#2563EB", "text": "#111827", "muted": "#6B7280",
    "danger": "#DC2626", "success": "#16A34A",
}

# (normal color, hover color)
BUTTON_COLORS = {
    "primary": ("#2563EB", "#1D4ED8"),
    "danger": ("#DC2626", "#B91C1C"),
    "success": ("#16A34A", "#15803D"),
    "gray": ("#6B7280", "#4B5563"),
}


class ScrollFrame(ctk.CTkScrollableFrame):
    """A CTkScrollableFrame that does NOT leak.

    PROBLEM (the reason the app became slow after some time):
    The original CTkScrollableFrame calls bind_all(...) for the mouse wheel and the
    Shift key every time one is created, and it never removes those bindings when the
    window is closed. After opening Comments / Members / Requests pop-ups (or after
    logging out and in) many times, hundreds of dead handlers stayed alive and ran on
    every mouse-wheel and key event.

    FIX: we block those private bind_all calls and register ONE shared handler for the
    whole application. It only talks to frames that are still alive.
    """
    _alive = []          # frames that currently exist
    _hooked = False      # is the single shared handler installed yet?

    def bind_all(self, sequence=None, func=None, add=None):
        return None      # ignore CustomTkinter's own (never removed) global bindings

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        ScrollFrame._alive.append(self)
        if not ScrollFrame._hooked:
            ScrollFrame._hooked = True
            root = self._root()   # the root window lives as long as the app (a frame does not)
            if "linux" in sys.platform:
                wheel_events = ("<Button-4>", "<Button-5>")
            else:
                wheel_events = ("<MouseWheel>",)
            for sequence in wheel_events:
                tkinter.Misc.bind_all(root, sequence, lambda e: ScrollFrame._dispatch("_mouse_wheel_all", e), add="+")
            for sequence, name in (("<KeyPress-Shift_L>", "_keyboard_shift_press_all"),
                                   ("<KeyPress-Shift_R>", "_keyboard_shift_press_all"),
                                   ("<KeyRelease-Shift_L>", "_keyboard_shift_release_all"),
                                   ("<KeyRelease-Shift_R>", "_keyboard_shift_release_all")):
                tkinter.Misc.bind_all(root, sequence, lambda e, n=name: ScrollFrame._dispatch(n, e), add="+")

    @staticmethod
    def _dispatch(method_name, event):
        for frame in list(ScrollFrame._alive):
            try:
                getattr(frame, method_name)(event)
            except Exception:
                pass     # a frame that is closing right now must never break the others

    def destroy(self):
        if self in ScrollFrame._alive:
            ScrollFrame._alive.remove(self)
        super().destroy()


def debounce(widget, command, delay=350):
    """Return a function for <KeyRelease>: run `command` only after the user has STOPPED
    typing for `delay` milliseconds.
    Before: every key press ran a database query (typing 'database' = 8 slow queries).
    Now: typing 'database' = 1 query."""
    state = {"job": None}

    def cancel(event=None):
        if state["job"] is not None:
            try:
                widget.after_cancel(state["job"])
            except Exception:
                pass
            state["job"] = None

    def run():
        state["job"] = None
        if widget.winfo_exists():
            command()

    def on_key(event=None):
        cancel()
        state["job"] = widget.after(delay, run)

    widget.bind("<Destroy>", cancel, add=True)   # page was closed: forget the waiting job
    return on_key


def show_error(message):
    messagebox.showerror("Error", message)


def show_info(message):
    messagebox.showinfo("Info", message)


def confirm(message):
    return messagebox.askyesno("Please confirm", message)


def handle_errors(function):
    """Decorator: if a database error happens, show a message instead of crashing."""
    @wraps(function)
    def wrapper(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except Error as error:
            show_error(f"Database error: {error}")
    return wrapper


def is_valid_date(text):
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return True
    except ValueError:
        return False


def fmt(value):
    """Turn a database value into text for the table."""
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value)


def make_button(parent, text, command, color="primary", width=90):
    normal, hover = BUTTON_COLORS[color]
    return ctk.CTkButton(parent, text=text, command=command, width=width,
                         fg_color=normal, hover_color=hover, corner_radius=8)


def make_toolbar(parent, title, buttons):
    """Page title on the left, buttons on the right.
    buttons = [(text, command, color), ...]"""
    bar = ctk.CTkFrame(parent, fg_color="transparent")
    bar.pack(fill="x", padx=20, pady=(15, 8))
    ctk.CTkLabel(bar, text=title, text_color=COLORS["text"],
                 font=ctk.CTkFont(size=24, weight="bold")).pack(side="left")
    for text, command, color in reversed(buttons):
        make_button(bar, text, command, color, width=82).pack(side="right", padx=3)
    return bar


def make_filter_bar(parent, options, command, with_search=False, hint="Search..."):
    """Optional search box + drop-down filter. Returns (search_entry, menu)."""
    bar = ctk.CTkFrame(parent, fg_color="transparent")
    bar.pack(fill="x", padx=20, pady=(0, 6))
    search_entry = None
    if with_search:
        search_entry = ctk.CTkEntry(bar, placeholder_text=hint, width=280)
        search_entry.pack(side="left", padx=(0, 10))
        search_entry.bind("<KeyRelease>", debounce(search_entry, command))
    menu = ctk.CTkOptionMenu(bar, values=options, width=170,
                             command=lambda value: command())
    menu.pack(side="left")
    return search_entry, menu


_table_style_ready = False


def _setup_table_style():
    """Set the table look ONE time. (Switching the ttk theme on every page change
    forces Tk to restyle every widget again, which is slow.)"""
    global _table_style_ready
    if _table_style_ready:
        return
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", rowheight=int(32 * UI_SCALE), font=("Segoe UI", int(11 * UI_SCALE)),
                    background="white", fieldbackground="white", borderwidth=0)
    style.configure("Treeview.Heading", font=("Segoe UI", int(11 * UI_SCALE), "bold"),
                    background="#E5E7EB", relief="flat")
    style.map("Treeview", background=[("selected", COLORS["primary"])])
    _table_style_ready = True


def make_table(parent, columns, widths=None):
    """Returns (frame, tree). Each row's iid is the database id."""
    _setup_table_style()

    frame = ctk.CTkFrame(parent, fg_color="white", corner_radius=12)
    tree = ttk.Treeview(frame, columns=columns, show="headings", selectmode="browse")
    for index, column in enumerate(columns):
        tree.heading(column, text=column)
        width = int((widths[index] if widths else 120) * UI_SCALE)
        tree.column(column, width=width, anchor="w")
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scrollbar.set)
    tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
    scrollbar.pack(side="right", fill="y", padx=(0, 4), pady=8)
    return frame, tree


def fill_table(tree, rows):
    """rows = [(id, values_tuple), ...] or [(id, values_tuple, tag), ...]"""
    selected = tree.selection()          # remember the selected row
    tree.delete(*tree.get_children())
    for row in rows:
        tag = row[2] if len(row) > 2 else ""
        tree.insert("", "end", iid=str(row[0]), values=row[1], tags=(tag,))
    if selected and tree.exists(selected[0]):
        tree.selection_set(selected[0])  # select it again after reloading


def selected_id(tree):
    """Return the selected row's id, or None (and warn the user)."""
    selection = tree.selection()
    if not selection:
        show_info("Please select a row first.")
        return None
    return selection[0]


def make_card(parent, title, value, subtitle="", color="primary"):
    card = ctk.CTkFrame(parent, fg_color="white", corner_radius=14)
    ctk.CTkLabel(card, text=title, text_color=COLORS["muted"],
                 font=ctk.CTkFont(size=13)).pack(anchor="w", padx=16, pady=(14, 0))
    ctk.CTkLabel(card, text=str(value), text_color=COLORS[color],
                 font=ctk.CTkFont(size=34, weight="bold")).pack(anchor="w", padx=16)
    ctk.CTkLabel(card, text=subtitle, text_color=COLORS["muted"],
                 font=ctk.CTkFont(size=11)).pack(anchor="w", padx=16, pady=(0, 12))
    return card


def ask_form(parent, title, fields, initial=None, validate=None):
    """Pop-up form. Returns a dict of the entered values, or None if cancelled.

    fields = [(key, label, kind, options), ...]
    kind is "text", "password", "textbox" or "choice" (options = list of strings)
    validate = function(data) that returns an error message or None
    """
    initial = initial or {}
    result = {"data": None}

    height = 150
    for field in fields:
        height += 135 if field[2] == "textbox" else 72

    window = ctk.CTkToplevel(parent)
    window.title(title)
    window.geometry(f"440x{height}")
    window.resizable(False, False)
    window.lift()
    window.after(150, window.grab_set)  # block the main window until closed

    widgets = {}
    for key, label, kind, options in fields:
        ctk.CTkLabel(window, text=label, anchor="w").pack(fill="x", padx=24, pady=(10, 0))
        if kind == "choice":
            widget = ctk.CTkOptionMenu(window, values=options or ["-"])
            widget.set(str(initial.get(key) or (options or ["-"])[0]))
        elif kind == "textbox":
            widget = ctk.CTkTextbox(window, height=80, border_width=1)
            widget.insert("1.0", initial.get(key) or "")
        else:
            widget = ctk.CTkEntry(window, show="*" if kind == "password" else "")
            widget.insert(0, str(initial.get(key) or ""))
        widget.pack(fill="x", padx=24)
        widgets[key] = (kind, widget)

    error_label = ctk.CTkLabel(window, text="", text_color=COLORS["danger"])
    error_label.pack(pady=(8, 0))

    def save():
        data = {}
        for key, (kind, widget) in widgets.items():
            if kind == "textbox":
                data[key] = widget.get("1.0", "end").strip()
            else:
                data[key] = widget.get().strip()
        if validate:
            problem = validate(data)
            if problem:
                error_label.configure(text=problem)
                return
        result["data"] = data
        window.destroy()

    buttons = ctk.CTkFrame(window, fg_color="transparent")
    buttons.pack(pady=8)
    make_button(buttons, "Save", save, "primary").pack(side="left", padx=6)
    make_button(buttons, "Cancel", window.destroy, "gray").pack(side="left", padx=6)

    parent.wait_window(window)
    return result["data"]


def make_filters(parent, command, menus, search_hint=None, entries=None):
    """A row with an optional search box and several drop-down filters.
    menus = {"name": [options], ...}   Returns (search_entry, {"name": menu})"""
    bar = ctk.CTkFrame(parent, fg_color="transparent")
    bar.pack(fill="x", padx=20, pady=(0, 6))
    search_entry = None
    if search_hint:
        search_entry = ctk.CTkEntry(bar, placeholder_text=search_hint, width=210)
        search_entry.pack(side="left", padx=(0, 8))
        search_entry.bind("<KeyRelease>", debounce(search_entry, command))
    widgets = {}
    for name, hint in (entries or {}).items():          # extra search boxes (e.g. course code)
        entry = ctk.CTkEntry(bar, placeholder_text=hint, width=200)
        entry.pack(side="left", padx=(0, 8))
        entry.bind("<KeyRelease>", debounce(entry, command))
        widgets[name] = entry
    for name, options in menus.items():
        menu = ctk.CTkOptionMenu(bar, values=options, width=135, fg_color=COLORS["primary"],
                                 button_color="#1D4ED8", button_hover_color="#1E40AF",
                                 command=lambda value: command())
        menu.pack(side="left", padx=(0, 8))
        widgets[name] = menu
    return search_entry, widgets


def make_action_bar(parent, label, buttons):
    """A row of buttons that act on the selected table row."""
    bar = ctk.CTkFrame(parent, fg_color="transparent")
    bar.pack(fill="x", padx=20, pady=(0, 4))
    ctk.CTkLabel(bar, text=label, text_color=COLORS["muted"]).pack(side="left", padx=(4, 8))
    for text, command, color in buttons:
        make_button(bar, text, command, color, width=112).pack(side="left", padx=3)
    return bar
