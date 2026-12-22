# planner.py - MODULE 5: to-do list, daily/weekly plan, progress.

import customtkinter as ctk

from app.core import session
from app.core.db_connection import execute, fetch_all, fetch_one, insert
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        is_valid_date, make_filter_bar, make_table, make_toolbar,
                        selected_id)

PRIORITIES = ["High", "Medium", "Low"]


def validate_task(data):
    if not data["title"]:
        return "Task title is required."
    if data["due_date"] and not is_valid_date(data["due_date"]):
        return "Due date must look like 2026-12-31 (or leave it empty)."
    return None


class TasksPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Study Planner / To-Do", [
            ("Add", self.add_task, "primary"),
            ("Edit", self.edit_task, "gray"),
            ("Done / Undo", self.toggle_done, "success"),
            ("Delete", self.delete_task, "danger"),
            ("Refresh", self.load_data, "gray"),
        ])
        _, self.filter_menu = make_filter_bar(
            self, ["All", "Today (daily plan)", "Next 7 days (weekly plan)", "Pending", "Done"], self.load_data)

        progress_box = ctk.CTkFrame(self, fg_color="transparent")
        progress_box.pack(fill="x", padx=24, pady=(0, 4))
        self.progress_label = ctk.CTkLabel(progress_box, text="", anchor="w")
        self.progress_label.pack(side="left")
        self.progress_bar = ctk.CTkProgressBar(progress_box, width=300)
        self.progress_bar.pack(side="left", padx=12)

        frame, self.tree = make_table(self, ["Task", "Priority", "Due date", "Status"], [380, 100, 120, 100])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.tree.tag_configure("done", foreground=COLORS["muted"])
        self.tree.tag_configure("high", foreground=COLORS["danger"])
        self.load_data()

    @handle_errors
    def load_data(self):
        sql = "SELECT * FROM tasks WHERE user_id = %s"
        choice = self.filter_menu.get()
        if choice.startswith("Today"):
            sql += " AND due_date = CURDATE()"
        elif choice.startswith("Next 7"):
            sql += " AND due_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)"
        elif choice == "Pending":
            sql += " AND is_done = 0"
        elif choice == "Done":
            sql += " AND is_done = 1"
        sql += " ORDER BY is_done, FIELD(priority, 'High', 'Medium', 'Low'), due_date"
        rows = fetch_all(sql, (self.user["id"],))

        table_rows = []
        for r in rows:
            tag = "done" if r["is_done"] else ("high" if r["priority"] == "High" else "")
            table_rows.append((r["id"], (r["title"], r["priority"], fmt(r["due_date"]),
                                         "Done" if r["is_done"] else "Pending"), tag))
        fill_table(self.tree, table_rows)
        self.update_progress()

    def update_progress(self):
        stats = fetch_one("SELECT COUNT(*) AS total, COALESCE(SUM(is_done), 0) AS done "
                          "FROM tasks WHERE user_id = %s", (self.user["id"],))
        total, done = int(stats["total"]), int(stats["done"])
        self.progress_bar.set(done / total if total else 0)
        self.progress_label.configure(text=f"Study progress: {done} of {total} tasks done")

    def task_fields(self):
        return [
            ("title", "Task", "text", None),
            ("priority", "Priority", "choice", PRIORITIES),
            ("due_date", "Due date (YYYY-MM-DD, optional)", "text", None),
        ]

    @handle_errors
    def add_task(self):
        data = ask_form(self, "Add Task", self.task_fields(), {"priority": "Medium"}, validate_task)
        if data is None:
            return
        insert("INSERT INTO tasks (user_id, title, priority, due_date) VALUES (%s, %s, %s, %s)",
               (self.user["id"], data["title"], data["priority"], data["due_date"] or None))
        self.load_data()

    @handle_errors
    def edit_task(self):
        task_id = selected_id(self.tree)
        if task_id is None:
            return
        row = fetch_one("SELECT * FROM tasks WHERE id = %s AND user_id = %s", (task_id, self.user["id"]))
        initial = {"title": row["title"], "priority": row["priority"], "due_date": fmt(row["due_date"])}
        data = ask_form(self, "Edit Task", self.task_fields(), initial, validate_task)
        if data is None:
            return
        execute("UPDATE tasks SET title=%s, priority=%s, due_date=%s WHERE id=%s AND user_id=%s",
                (data["title"], data["priority"], data["due_date"] or None, task_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def toggle_done(self):
        task_id = selected_id(self.tree)
        if task_id is None:
            return
        execute("UPDATE tasks SET is_done = 1 - is_done WHERE id = %s AND user_id = %s",
                (task_id, self.user["id"]))
        self.load_data()

    @handle_errors
    def delete_task(self):
        task_id = selected_id(self.tree)
        if task_id is None:
            return
        if confirm("Delete this task?"):
            execute("DELETE FROM tasks WHERE id = %s AND user_id = %s", (task_id, self.user["id"]))
            self.load_data()
