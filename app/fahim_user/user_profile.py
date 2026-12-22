# user_profile.py - MODULE 1: profile, edit profile, change password.

import customtkinter as ctk
from mysql.connector import IntegrityError

from app.fahim_user import auth
from app.core import session
from app.core.config import DEPARTMENTS
from app.core.db_connection import execute
from app.core.ui_helpers import (COLORS, ask_form, handle_errors, make_button, make_toolbar,
                        show_error, show_info)


class ProfilePage(ctk.CTkFrame):
    def __init__(self, parent):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.user = session.get_user()
        make_toolbar(self, "My Profile", [])

        card = ctk.CTkFrame(self, fg_color="white", corner_radius=14)
        card.pack(fill="x", padx=20, pady=10)
        self.info_label = ctk.CTkLabel(card, text=self.info_text(), justify="left", anchor="w",
                                       font=ctk.CTkFont(size=15))
        self.info_label.pack(fill="x", padx=24, pady=20)

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.pack(anchor="w", padx=24, pady=(0, 20))
        make_button(buttons, "Edit Profile", self.edit_profile, width=130).pack(side="left", padx=(0, 8))
        make_button(buttons, "Change Password", self.change_password, "gray", width=150).pack(side="left")

    def info_text(self):
        return (f"Name:         {self.user['full_name']}\n"
                f"Student ID:   {self.user['student_id'] or '- (please add it)'}\n"
                f"Email:        {self.user['email']}\n"
                f"Role:         {self.user['role'].title()}\n"
                f"Department:   {self.user['department'] or '-'}\n"
                f"Intake:       {self.user['intake'] or '-'}\n"
                f"Section:      {self.user['section'] or '-'}")

    @handle_errors
    def edit_profile(self):
        # Student ID can be added once. After that only an admin can change it.
        can_set_id = not self.user["student_id"]

        def check(data):
            if len(data["name"]) < 3:
                return "Name must be at least 3 characters."
            if can_set_id:
                problem = auth.student_id_problem(data["student_id"])
                if problem:
                    return problem
            return auth.profile_problem(data["department"], data["intake"], data["section"])

        fields = [("name", "Full name", "text", None)]
        if can_set_id:
            fields.append(("student_id", "Student ID (cannot be changed later)", "text", None))
        fields += [("department", "Department", "choice", ["Select department"] + DEPARTMENTS),
                   ("intake", "Intake (e.g. 52)", "text", None),
                   ("section", "Section (optional)", "text", None)]
        initial = {"name": self.user["full_name"], "department": self.user["department"],
                   "intake": self.user["intake"], "section": self.user["section"]}
        data = ask_form(self, "Edit Profile", fields, initial, check)
        if data is None:
            return
        try:
            execute("UPDATE users SET full_name = %s, department = %s, intake = %s, section = %s WHERE id = %s",
                    (data["name"], data["department"], data["intake"], data["section"], self.user["id"]))
            if can_set_id:
                execute("UPDATE users SET student_id = %s WHERE id = %s AND student_id IS NULL",
                        (data["student_id"].upper(), self.user["id"]))
                self.user["student_id"] = data["student_id"].upper()
        except IntegrityError:
            show_error("This Student ID is already used by another account.")
            return
        self.user["full_name"] = data["name"]
        self.user["department"] = data["department"]
        self.user["intake"] = data["intake"]
        self.user["section"] = data["section"]
        self.info_label.configure(text=self.info_text())
        show_info("Profile updated.")

    @handle_errors
    def change_password(self):
        def check(data):
            if data["new"] != data["confirm"]:
                return "New passwords do not match."
            return None
        data = ask_form(self, "Change Password", [
            ("old", "Old password", "password", None),
            ("new", "New password", "password", None),
            ("confirm", "Confirm new password", "password", None)], validate=check)
        if data is None:
            return
        ok, message = auth.change_password(self.user["id"], data["old"], data["new"])
        (show_info if ok else show_error)(message)
