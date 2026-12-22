# courses.py - MODULE 2: courses + attendance.

import customtkinter as ctk
from mysql.connector import IntegrityError

from app.core import session
from app.core.config import GRADE_POINTS, LOW_ATTENDANCE_LIMIT
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        make_table, make_toolbar, selected_id, show_error)

COURSE_FIELDS = [
    ("code", "Course code (e.g. CSE101)", "text", None),
    ("name", "Course name", "text", None),
    ("credit", "Credit (e.g. 3)", "text", None),
    ("semester", "Semester (e.g. Spring 2026)", "text", None),
    ("grade", "Grade (optional, set it after results)", "choice", ["-"] + list(GRADE_POINTS)),
]


def attendance_percent(attended, total):
    if total == 0:
        return 0.0
    return attended * 100 / total


def get_course_choices(user_id):
    """Course list for drop-downs, like '3 - CSE101 Programming'."""
    rows = fetch_all(
        "SELECT id, course_code, course_name FROM courses "
        "WHERE user_id = %s ORDER BY course_code", (user_id,))
    return [f"{r['id']} - {r['course_code']} {r['course_name']}" for r in rows]


def choice_to_id(choice_text):
    return int(choice_text.split(" - ")[0])


def validate_course(data):
    if not data["code"] or not data["name"] or not data["semester"]:
        return "Code, name and semester are required."
    try:
        credit = float(data["credit"])
    except ValueError:
        return "Credit must be a number."
    if credit <= 0 or credit > 6:
        return "Credit must be between 0 and 6."
    return None


class CoursesPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()

        make_toolbar(self, "My Courses", [
            ("Add", self.add_course, "primary"),
            ("Edit", self.edit_course, "gray"),
            ("Delete", self.delete_course, "danger"),
            ("Present +1", self.mark_present, "success"),
            ("Absent +1", self.mark_absent, "gray"),
            ("Refresh", self.load_data, "gray"),
        ])
        self.warning_label = ctk.CTkLabel(self, text="", text_color=COLORS["danger"], anchor="w")
        self.warning_label.pack(fill="x", padx=24)

        frame, self.tree = make_table(
            self, ["Code", "Name", "Credit", "Semester", "Grade", "Attended", "Total", "Attendance %"],
            [80, 220, 60, 120, 60, 80, 60, 110])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.tree.tag_configure("low", foreground=COLORS["danger"])
        self.load_data()

    @handle_errors
    def load_data(self):
        rows = fetch_all("SELECT * FROM courses WHERE user_id = %s ORDER BY semester, course_code",
                         (self.user["id"],))
        table_rows = []
        low_courses = []
        for r in rows:
            percent = attendance_percent(r["attended_classes"], r["total_classes"])
            is_low = r["total_classes"] > 0 and percent < LOW_ATTENDANCE_LIMIT
            if is_low:
                low_courses.append(r["course_code"])
            values = (r["course_code"], r["course_name"], r["credit"], r["semester"],
                      fmt(r["grade"]), r["attended_classes"], r["total_classes"], f"{percent:.1f}%")
            table_rows.append((r["id"], values, "low" if is_low else ""))
        fill_table(self.tree, table_rows)

        if low_courses:
            self.warning_label.configure(
                text=f"⚠ Low attendance (below {LOW_ATTENDANCE_LIMIT}%): " + ", ".join(low_courses))
        else:
            self.warning_label.configure(text="")

    @handle_errors
    def add_course(self):
        data = ask_form(self, "Add Course", COURSE_FIELDS, validate=validate_course)
        if data is None:
            return
        try:
            insert("INSERT INTO courses (user_id, course_code, course_name, credit, semester, grade) "
                   "VALUES (%s, %s, %s, %s, %s, %s)",
                   (self.user["id"], data["code"].upper(), data["name"], float(data["credit"]),
                    data["semester"], None if data["grade"] == "-" else data["grade"]))
        except IntegrityError:
            show_error("This course already exists in that semester.")
            return
        self.load_data()

    @handle_errors
    def edit_course(self):
        course_id = selected_id(self.tree)
        if course_id is None:
            return
        row = fetch_one("SELECT * FROM courses WHERE id = %s AND user_id = %s",
                        (course_id, self.user["id"]))
        initial = {"code": row["course_code"], "name": row["course_name"], "credit": row["credit"],
                   "semester": row["semester"], "grade": row["grade"] or "-"}
        data = ask_form(self, "Edit Course", COURSE_FIELDS, initial, validate_course)
        if data is None:
            return
        try:
            execute("UPDATE courses SET course_code=%s, course_name=%s, credit=%s, semester=%s, grade=%s "
                    "WHERE id=%s AND user_id=%s",
                    (data["code"].upper(), data["name"], float(data["credit"]), data["semester"],
                     None if data["grade"] == "-" else data["grade"], course_id, self.user["id"]))
        except IntegrityError:
            show_error("Another course with this code already exists in that semester.")
            return
        self.load_data()

    @handle_errors
    def delete_course(self):
        course_id = selected_id(self.tree)
        if course_id is None:
            return
        if confirm("Delete this course? Its exams will also be deleted."):
            execute("DELETE FROM courses WHERE id = %s AND user_id = %s", (course_id, self.user["id"]))
            self.load_data()

    @handle_errors
    def mark_present(self):
        course_id = selected_id(self.tree)
        if course_id is None:
            return
        execute("UPDATE courses SET total_classes = total_classes + 1, "
                "attended_classes = attended_classes + 1 WHERE id = %s AND user_id = %s",
                (course_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def mark_absent(self):
        course_id = selected_id(self.tree)
        if course_id is None:
            return
        execute("UPDATE courses SET total_classes = total_classes + 1 "
                "WHERE id = %s AND user_id = %s", (course_id, self.user["id"]))
        self.load_data()
