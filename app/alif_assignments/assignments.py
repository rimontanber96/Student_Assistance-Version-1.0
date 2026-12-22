# assignments.py - MODULE 3 (part 1): assignments.

from datetime import date

import customtkinter as ctk

from app.core import session
from app.esha_academic.courses import choice_to_id, get_course_choices
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        is_valid_date, make_filter_bar, make_table, make_toolbar,
                        selected_id, show_info)

STATUS_LIST = ["Pending", "In Progress", "Done"]


def validate_assignment(data):
    if not data["title"]:
        return "Title is required."
    if not is_valid_date(data["due_date"]):
        return "Due date must look like 2026-12-31."
    return None


class AssignmentsPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Assignments", [
            ("Add", self.add_assignment, "primary"),
            ("Edit", self.edit_assignment, "gray"),
            ("Mark Done", self.mark_done, "success"),
            ("Delete", self.delete_assignment, "danger"),
            ("Refresh", self.load_data, "gray"),
        ])
        _, self.filter_menu = make_filter_bar(self, ["All"] + STATUS_LIST, self.load_data)
        frame, self.tree = make_table(self, ["Title", "Course", "Due date", "Status"],
                                      [350, 120, 120, 120])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.tree.tag_configure("overdue", foreground=COLORS["danger"])
        self.tree.tag_configure("done", foreground=COLORS["muted"])
        self.load_data()

    @handle_errors
    def load_data(self):
        sql = ("SELECT a.id, a.title, c.course_code, a.due_date, a.status FROM assignments a "
               "LEFT JOIN courses c ON c.id = a.course_id WHERE a.user_id = %s")
        params = [self.user["id"]]
        if self.filter_menu.get() != "All":
            sql += " AND a.status = %s"
            params.append(self.filter_menu.get())
        sql += " ORDER BY a.due_date"
        rows = fetch_all(sql, tuple(params))

        table_rows = []
        for r in rows:
            tag = ""
            if r["status"] == "Done":
                tag = "done"
            elif r["due_date"] < date.today():
                tag = "overdue"
            table_rows.append((r["id"], (r["title"], fmt(r["course_code"]), fmt(r["due_date"]), r["status"]), tag))
        fill_table(self.tree, table_rows)

    def build_fields(self):
        courses = ["0 - No course"] + get_course_choices(self.user["id"])
        return [
            ("title", "Title", "text", None),
            ("course", "Course", "choice", courses),
            ("due_date", "Due date (YYYY-MM-DD)", "text", None),
            ("status", "Status", "choice", STATUS_LIST),
            ("description", "Description (optional)", "textbox", None),
        ]

    @handle_errors
    def add_assignment(self):
        data = ask_form(self, "Add Assignment", self.build_fields(), validate=validate_assignment)
        if data is None:
            return
        course_id = choice_to_id(data["course"]) or None   # 0 means no course
        insert("INSERT INTO assignments (user_id, course_id, title, description, due_date, status) "
               "VALUES (%s, %s, %s, %s, %s, %s)",
               (self.user["id"], course_id, data["title"], data["description"],
                data["due_date"], data["status"]))
        self.load_data()

    @handle_errors
    def edit_assignment(self):
        assignment_id = selected_id(self.tree)
        if assignment_id is None:
            return
        row = fetch_one("SELECT * FROM assignments WHERE id = %s AND user_id = %s",
                        (assignment_id, self.user["id"]))
        fields = self.build_fields()
        current_course = "0 - No course"
        for choice in fields[1][3]:
            if choice.startswith(f"{row['course_id']} - "):
                current_course = choice
        initial = {"title": row["title"], "course": current_course, "due_date": fmt(row["due_date"]),
                   "status": row["status"], "description": row["description"]}
        data = ask_form(self, "Edit Assignment", fields, initial, validate_assignment)
        if data is None:
            return
        execute("UPDATE assignments SET course_id=%s, title=%s, description=%s, due_date=%s, status=%s "
                "WHERE id=%s AND user_id=%s",
                (choice_to_id(data["course"]) or None, data["title"], data["description"],
                 data["due_date"], data["status"], assignment_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def mark_done(self):
        assignment_id = selected_id(self.tree)
        if assignment_id is None:
            return
        execute("UPDATE assignments SET status = 'Done' WHERE id = %s AND user_id = %s",
                (assignment_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def delete_assignment(self):
        assignment_id = selected_id(self.tree)
        if assignment_id is None:
            return
        if confirm("Delete this assignment?"):
            execute("DELETE FROM assignments WHERE id = %s AND user_id = %s",
                    (assignment_id, self.user["id"]))
            self.load_data()
