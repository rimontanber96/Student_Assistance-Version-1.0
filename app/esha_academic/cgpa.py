# cgpa.py - MODULE 2: SGPA, CGPA and Target CGPA calculator.
# Grade points come from config.py (GRADE_POINTS), so the system is configurable.

import customtkinter as ctk

from app.core import session
from app.core.config import GRADE_POINTS, MAX_GPA
from app.core.db_connection import fetch_all
from app.core.ui_helpers import (COLORS, fill_table, handle_errors, make_button, make_table,
                        make_toolbar)


class CgpaPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        self.cgpa = 0.0
        self.credits = 0.0

        make_toolbar(self, "SGPA / CGPA Calculator", [("Refresh", self.load_data, "gray")])

        self.cgpa_label = ctk.CTkLabel(self, text="", text_color=COLORS["primary"],
                                       font=ctk.CTkFont(size=22, weight="bold"), anchor="w")
        self.cgpa_label.pack(fill="x", padx=24)
        ctk.CTkLabel(self, text="Tip: set a grade on each course (Courses page) to see results here.",
                     text_color=COLORS["muted"], anchor="w").pack(fill="x", padx=24)

        frame, self.tree = make_table(self, ["Semester", "Credits", "SGPA"], [250, 120, 120])
        frame.pack(fill="both", expand=True, padx=20, pady=10)

        # Target CGPA section
        box = ctk.CTkFrame(self, fg_color="white", corner_radius=14)
        box.pack(fill="x", padx=20, pady=(0, 15))
        ctk.CTkLabel(box, text="Target CGPA Calculator",
                     font=ctk.CTkFont(size=15, weight="bold")).grid(row=0, column=0, columnspan=4,
                                                                    sticky="w", padx=16, pady=(12, 4))
        self.target_entry = ctk.CTkEntry(box, placeholder_text="Target CGPA (e.g. 3.50)", width=190)
        self.target_entry.grid(row=1, column=0, padx=(16, 8), pady=8)
        self.next_credits_entry = ctk.CTkEntry(box, placeholder_text="Next semester credits", width=190)
        self.next_credits_entry.grid(row=1, column=1, padx=8, pady=8)
        make_button(box, "Calculate", self.calculate_target, width=100).grid(row=1, column=2, padx=8)
        self.target_result = ctk.CTkLabel(box, text="", wraplength=700, anchor="w", justify="left")
        self.target_result.grid(row=2, column=0, columnspan=4, sticky="w", padx=16, pady=(0, 12))
        self.load_data()

    @handle_errors
    def load_data(self):
        rows = fetch_all("SELECT semester, credit, grade FROM courses "
                         "WHERE user_id = %s AND grade IS NOT NULL", (self.user["id"],))
        semesters = {}          # semester name -> [total points, total credits]
        total_points = 0.0
        total_credits = 0.0
        for r in rows:
            if r["grade"] not in GRADE_POINTS:
                continue
            credit = float(r["credit"])
            points = GRADE_POINTS[r["grade"]] * credit
            entry = semesters.setdefault(r["semester"], [0.0, 0.0])
            entry[0] += points
            entry[1] += credit
            total_points += points
            total_credits += credit

        table_rows = []
        for name, (points, credits) in semesters.items():
            table_rows.append((name, (name, credits, f"{points / credits:.2f}")))
        fill_table(self.tree, table_rows)

        self.credits = total_credits
        self.cgpa = total_points / total_credits if total_credits > 0 else 0.0
        self.cgpa_label.configure(text=f"Current CGPA: {self.cgpa:.2f}   ({total_credits:g} credits completed)")

    def calculate_target(self):
        try:
            target = float(self.target_entry.get())
            next_credits = float(self.next_credits_entry.get())
        except ValueError:
            self.target_result.configure(text="Please enter numbers only.", text_color=COLORS["danger"])
            return
        if not (0 < target <= MAX_GPA) or next_credits <= 0:
            self.target_result.configure(
                text=f"Target must be between 0 and {MAX_GPA}, and credits must be above 0.",
                text_color=COLORS["danger"])
            return

        # target = (cgpa*done + sgpa*next) / (done + next)  ->  solve for sgpa
        needed = (target * (self.credits + next_credits) - self.cgpa * self.credits) / next_credits
        if needed > MAX_GPA:
            text = f"Needed SGPA is {needed:.2f}, which is above the maximum {MAX_GPA}. Not possible in one semester."
            color = COLORS["danger"]
        elif needed <= 0:
            text = "You have already reached this target. Just keep passing your courses!"
            color = COLORS["success"]
        else:
            text = f"You need an SGPA of {needed:.2f} in your next {next_credits:g} credits to reach CGPA {target:.2f}."
            color = COLORS["primary"]
        self.target_result.configure(text=text, text_color=color)
