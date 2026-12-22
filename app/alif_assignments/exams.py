# exams.py - MODULE 3 (part 2): exam schedule.

import customtkinter as ctk

from app.core import session
from app.core.config import EXAM_TYPES
from app.esha_academic.courses import choice_to_id, get_course_choices
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        is_valid_date, make_filter_bar, make_table, make_toolbar,
                        selected_id, show_info)


def validate_exam(data):
    if not is_valid_date(data["exam_date"]):
        return "Exam date must look like 2026-12-31."
    return None


class ExamsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Exam Schedule", [
            ("Add", self.add_exam, "primary"),
            ("Edit", self.edit_exam, "gray"),
            ("Delete", self.delete_exam, "danger"),
            ("Refresh", self.load_data, "gray"),
        ])
        _, self.filter_menu = make_filter_bar(self, ["Upcoming", "Past", "All"], self.load_data)
        frame, self.tree = make_table(self, ["Course", "Type", "Date", "Room"], [250, 120, 120, 120])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.load_data()

    @handle_errors
    def load_data(self):
        sql = ("SELECT e.id, c.course_code, c.course_name, e.exam_type, e.exam_date, e.room "
               "FROM exams e JOIN courses c ON c.id = e.course_id WHERE e.user_id = %s")
        choice = self.filter_menu.get()
        if choice == "Upcoming":
            sql += " AND e.exam_date >= CURDATE()"
        elif choice == "Past":
            sql += " AND e.exam_date < CURDATE()"
        sql += " ORDER BY e.exam_date"
        rows = fetch_all(sql, (self.user["id"],))
        fill_table(self.tree, [
            (r["id"], (f"{r['course_code']} {r['course_name']}", r["exam_type"],
                       fmt(r["exam_date"]), r["room"])) for r in rows])

    def build_fields(self):
        courses = get_course_choices(self.user["id"])
        return [
            ("course", "Course", "choice", courses),
            ("exam_type", "Assessment type", "choice", EXAM_TYPES),
            ("exam_date", "Exam date (YYYY-MM-DD)", "text", None),
            ("room", "Room (optional)", "text", None),
        ]

    @handle_errors
    def add_exam(self):
        if not get_course_choices(self.user["id"]):
            show_info("Please add a course first (Courses page).")
            return
        data = ask_form(self, "Add Exam", self.build_fields(), validate=validate_exam)
        if data is None:
            return
        insert("INSERT INTO exams (user_id, course_id, exam_type, exam_date, room) "
               "VALUES (%s, %s, %s, %s, %s)",
               (self.user["id"], choice_to_id(data["course"]), data["exam_type"],
                data["exam_date"], data["room"]))
        self.load_data()

    @handle_errors
    def edit_exam(self):
        exam_id = selected_id(self.tree)
        if exam_id is None:
            return
        row = fetch_one("SELECT * FROM exams WHERE id = %s AND user_id = %s", (exam_id, self.user["id"]))
        fields = self.build_fields()
        current_course = fields[0][3][0]
        for choice in fields[0][3]:
            if choice.startswith(f"{row['course_id']} - "):
                current_course = choice
        initial = {"course": current_course, "exam_type": row["exam_type"],
                   "exam_date": fmt(row["exam_date"]), "room": row["room"]}
        data = ask_form(self, "Edit Exam", fields, initial, validate_exam)
        if data is None:
            return
        execute("UPDATE exams SET course_id=%s, exam_type=%s, exam_date=%s, room=%s "
                "WHERE id=%s AND user_id=%s",
                (choice_to_id(data["course"]), data["exam_type"], data["exam_date"],
                 data["room"], exam_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def delete_exam(self):
        exam_id = selected_id(self.tree)
        if exam_id is None:
            return
        if confirm("Delete this exam?"):
            execute("DELETE FROM exams WHERE id = %s AND user_id = %s", (exam_id, self.user["id"]))
            self.load_data()
