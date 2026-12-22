# admin.py - MODULE 1 + 4: Admin panel (manage users, review reported materials).

import customtkinter as ctk
from mysql.connector import IntegrityError

from app.core import session
from app.fahim_user.auth import hash_password, password_problem, student_id_problem
from app.core.config import DEPARTMENTS
from app.core.db_connection import execute, fetch_all, fetch_one
from app.core.ui_helpers import (COLORS, ask_form, confirm, fill_table, fmt, handle_errors,
                        make_filters, make_table, make_toolbar, selected_id,
                        show_error, show_info)


class UsersPanel(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "Users", [
            ("Activate / Deactivate", self.toggle_active, "primary"),
            ("Change Role", self.toggle_role, "gray"),
            ("Reset Password", self.reset_password, "gray"),
            ("Set Student ID", self.set_student_id, "gray"),
            ("Refresh", self.load_data, "gray"),
        ])
        self.search_entry, menus = make_filters(
            self, self.load_data, {"department": ["All departments"] + DEPARTMENTS},
            "Search name, ID or email...")
        self.department_menu = menus["department"]
        frame, self.tree = make_table(
            self, ["Name", "Student ID", "Email", "Role", "Department", "Intake", "Section", "Status", "Joined"],
            [140, 100, 190, 65, 100, 60, 60, 85, 85])
        frame.pack(fill="both", expand=True, padx=20, pady=10)
        self.tree.tag_configure("inactive", foreground=COLORS["danger"])

    @handle_errors
    def load_data(self):
        if not session.is_admin():       # double check: only admins may see this
            show_error("Admins only.")
            return
        like = f"%{self.search_entry.get().strip()}%"
        sql = "SELECT * FROM users WHERE (full_name LIKE %s OR email LIKE %s OR student_id LIKE %s)"
        params = [like, like, like]
        if self.department_menu.get() != "All departments":
            sql += " AND department = %s"
            params.append(self.department_menu.get())
        sql += " ORDER BY created_at DESC"
        rows = fetch_all(sql, tuple(params))
        fill_table(self.tree, [
            (r["id"], (r["full_name"], r["student_id"] or "", r["email"], r["role"], r["department"], r["intake"], r["section"],
                       "Active" if r["is_active"] else "Deactivated", str(r["created_at"])[:10]),
             "" if r["is_active"] else "inactive") for r in rows])

    def pick_other_user(self):
        """Return the selected user id, but never the admin's own id."""
        user_id = selected_id(self.tree)
        if user_id is None:
            return None
        if int(user_id) == self.user["id"]:
            show_error("You cannot change your own account here.")
            return None
        return int(user_id)

    @handle_errors
    def toggle_active(self):
        user_id = self.pick_other_user()
        if user_id is not None and session.is_admin():
            execute("UPDATE users SET is_active = 1 - is_active WHERE id = %s", (user_id,))
            self.load_data()

    @handle_errors
    def toggle_role(self):
        user_id = self.pick_other_user()
        if user_id is not None and session.is_admin():
            execute("UPDATE users SET role = IF(role = 'admin', 'student', 'admin') WHERE id = %s", (user_id,))
            self.load_data()

    @handle_errors
    def set_student_id(self):
        user_id = selected_id(self.tree)
        if user_id is None or not session.is_admin():
            return
        data = ask_form(self, "Set Student ID", [("student_id", "Student ID", "text", None)],
                        validate=lambda d: student_id_problem(d["student_id"]))
        if data is None:
            return
        try:
            execute("UPDATE users SET student_id = %s WHERE id = %s", (data["student_id"].upper(), user_id))
        except IntegrityError:
            show_error("This Student ID is already used by another account.")
            return
        self.load_data()

    @handle_errors
    def reset_password(self):
        user_id = self.pick_other_user()
        if user_id is None or not session.is_admin():
            return
        data = ask_form(self, "Reset Password",
                        [("password", "Temporary new password", "password", None)],
                        validate=lambda d: password_problem(d["password"]))
        if data is None:
            return
        execute("UPDATE users SET password_hash = %s WHERE id = %s",
                (hash_password(data["password"]), user_id))
        show_info("Password reset. Tell the user to change it after logging in.")


class ReportsPanel(ctk.CTkFrame):
    """Admin reviews materials that students reported."""

    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        make_toolbar(self, "Reported Materials", [
            ("Details", self.show_details, "primary"),
            ("Delete Material", self.delete_material, "danger"),
            ("Dismiss Report", self.dismiss, "gray"),
            ("Refresh", self.load_data, "gray"),
        ])
        _, menus = make_filters(self, self.load_data, {"status": ["Open", "Resolved", "All"]})
        self.status_menu = menus["status"]
        frame, self.tree = make_table(
            self, ["Material", "Course", "Owner", "Reason", "Reported by", "Date", "Status"],
            [200, 75, 120, 150, 120, 90, 70])
        frame.pack(fill="both", expand=True, padx=20, pady=10)

    @handle_errors
    def load_data(self):
        if not session.is_admin():
            show_error("Admins only.")
            return
        sql = ("SELECT r.id, r.reason, r.status, r.created_at, m.title, m.course_code, "
               "ou.full_name AS owner, ru.full_name AS reporter FROM material_reports r "
               "JOIN materials m ON m.id = r.material_id "
               "JOIN users ou ON ou.id = m.owner_id JOIN users ru ON ru.id = r.reporter_id")
        params = ()
        if self.status_menu.get() != "All":
            sql += " WHERE r.status = %s"
            params = (self.status_menu.get().lower(),)
        sql += " ORDER BY r.created_at DESC"
        rows = fetch_all(sql, params)
        fill_table(self.tree, [
            (r["id"], (r["title"], r["course_code"], r["owner"], r["reason"], r["reporter"],
                       fmt(r["created_at"])[:10], r["status"])) for r in rows])

    @handle_errors
    def show_details(self):
        report_id = selected_id(self.tree)
        if report_id is None:
            return
        row = fetch_one("SELECT r.reason, r.details, m.title FROM material_reports r "
                        "JOIN materials m ON m.id = r.material_id WHERE r.id = %s", (report_id,))
        show_info(f"Material: {row['title']}\nReason: {row['reason']}\n\n{row['details'] or '(no details)'}")

    @handle_errors
    def delete_material(self):
        report_id = selected_id(self.tree)
        if report_id is None or not session.is_admin():
            return
        row = fetch_one("SELECT material_id FROM material_reports WHERE id = %s", (report_id,))
        if row and confirm("Delete the reported material for everyone?"):
            execute("DELETE FROM materials WHERE id = %s", (row["material_id"],))  # reports are deleted too
            self.load_data()

    @handle_errors
    def dismiss(self):
        report_id = selected_id(self.tree)
        if report_id is None or not session.is_admin():
            return
        execute("UPDATE material_reports SET status = 'resolved' WHERE id = %s", (report_id,))
        self.load_data()


class AdminPage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        if not session.is_admin():
            ctk.CTkLabel(self, text="Admins only.", text_color=COLORS["danger"]).pack(pady=40)
            return
        self.panels = {"Users": UsersPanel(self), "Reported Materials": ReportsPanel(self)}
        selector = ctk.CTkSegmentedButton(self, values=list(self.panels), command=self.show_panel)
        selector.pack(anchor="w", padx=20, pady=(14, 0))
        selector.set("Users")
        self.show_panel("Users")

    def show_panel(self, name):
        for panel in self.panels.values():
            panel.pack_forget()
        self.panels[name].pack(fill="both", expand=True)
        self.panels[name].load_data()
