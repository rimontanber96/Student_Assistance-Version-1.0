# dashboard.py - home page with summary cards and short lists.

import customtkinter as ctk

from app.core import session
from app.core.config import LOW_ATTENDANCE_LIMIT
from app.core.db_connection import fetch_all, fetch_one
from app.rimon_materials.materials import get_visible_materials
from app.core.ui_helpers import COLORS, fmt, handle_errors, make_card, make_toolbar


def make_list_panel(parent, title, lines):
    panel = ctk.CTkFrame(parent, fg_color="white", corner_radius=14)
    ctk.CTkLabel(panel, text=title, font=ctk.CTkFont(size=15, weight="bold"),
                 text_color=COLORS["text"]).pack(anchor="w", padx=16, pady=(14, 6))
    if not lines:
        lines = ["Nothing here yet."]
    for line in lines:
        ctk.CTkLabel(panel, text="• " + line, anchor="w", justify="left", wraplength=260,
                     text_color=COLORS["muted"]).pack(fill="x", padx=16, pady=2)
    ctk.CTkLabel(panel, text="").pack(pady=4)
    return panel


class DashboardPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Dashboard", [("Refresh", self.build, "gray")])
        self.body = None
        self.build()

    @handle_errors
    def build(self):
        if self.body is not None:
            self.body.destroy()
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="both", expand=True, padx=20)
        uid = self.user["id"]

        # ONE query instead of five: every query to the online database costs a network round trip.
        counts = fetch_one(
            "SELECT "
            "(SELECT COUNT(*) FROM courses WHERE user_id = %s) AS courses, "
            "(SELECT COUNT(*) FROM assignments WHERE user_id = %s AND status <> 'Done') AS pending, "
            "(SELECT COUNT(*) FROM exams WHERE user_id = %s AND exam_date >= CURDATE()) AS exams, "
            "(SELECT COALESCE(SUM(attended_classes), 0) FROM courses WHERE user_id = %s) AS attended, "
            "(SELECT COALESCE(SUM(total_classes), 0) FROM courses WHERE user_id = %s) AS total, "
            "(SELECT COUNT(*) FROM courses WHERE user_id = %s AND total_classes > 0 "
            " AND attended_classes * 100 / total_classes < %s) AS low",
            (uid, uid, uid, uid, uid, uid, LOW_ATTENDANCE_LIMIT))
        courses, pending, exams, low = (int(counts[k]) for k in ("courses", "pending", "exams", "low"))
        total_classes = int(counts["total"])
        percent = int(counts["attended"]) * 100 / total_classes if total_classes else 0

        # --- cards row ---
        cards = ctk.CTkFrame(self.body, fg_color="transparent")
        cards.pack(fill="x")
        card_data = [
            ("Total Courses", courses, "this semester & before", "primary"),
            ("Pending Assignments", pending, "not marked done", "danger" if pending else "success"),
            ("Upcoming Exams", exams, "from today onwards", "primary"),
            ("Attendance", f"{percent:.0f}%", f"{low} course(s) below {LOW_ATTENDANCE_LIMIT}%",
             "danger" if low else "success"),
        ]
        for column, (title, value, subtitle, color) in enumerate(card_data):
            cards.columnconfigure(column, weight=1, uniform="card")
            make_card(cards, title, value, subtitle, color).grid(row=0, column=column, padx=6, pady=6, sticky="nsew")

        # --- lists row ---
        tasks = fetch_all("SELECT title, priority FROM tasks WHERE user_id = %s AND is_done = 0 "
                          "AND due_date <= CURDATE() ORDER BY FIELD(priority, 'High', 'Medium', 'Low') LIMIT 5", (uid,))
        deadlines = fetch_all("SELECT title, due_date FROM assignments WHERE user_id = %s AND status <> 'Done' "
                              "ORDER BY due_date LIMIT 5", (uid,))
        materials = get_visible_materials(self.user, limit=5)

        lists = ctk.CTkFrame(self.body, fg_color="transparent")
        lists.pack(fill="both", expand=True, pady=(8, 0))
        panels = [
            ("Today's Tasks (incl. overdue)", [f"{t['title']} [{t['priority']}]" for t in tasks]),
            ("Next Deadlines", [f"{d['title']} - {fmt(d['due_date'])}" for d in deadlines]),
            ("Recent Study Materials", [f"{m['title']} (by {m['owner']})" for m in materials]),
        ]
        for column, (title, lines) in enumerate(panels):
            lists.columnconfigure(column, weight=1, uniform="list")
            make_list_panel(lists, title, lines).grid(row=0, column=column, padx=6, pady=6, sticky="nsew")
