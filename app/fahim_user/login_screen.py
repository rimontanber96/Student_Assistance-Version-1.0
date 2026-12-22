# login_screen.py - Login + Registration screen (MODULE 1).

import webbrowser

import customtkinter as ctk
from mysql.connector import Error

from app.fahim_user import auth
from app.core import session
from app.core.config import APP_NAME, DEPARTMENTS, SUPPORT_EMAIL
from app.core.ui_helpers import COLORS, ScrollFrame, make_button


class LoginScreen(ctk.CTkFrame):
    def __init__(self, parent, on_login):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.on_login = on_login  # function to call after a successful login

        # A scrollable area: on small screens the card can never be cut off.
        outer = ScrollFrame(self, fg_color=COLORS["bg"])
        outer.pack(fill="both", expand=True)
        card = ctk.CTkFrame(outer, fg_color="white", corner_radius=18)
        card.pack(pady=(30, 30))

        ctk.CTkLabel(card, text="🎓", font=ctk.CTkFont(size=36)).pack(pady=(16, 0))
        ctk.CTkLabel(card, text=APP_NAME, text_color=COLORS["text"],
                     font=ctk.CTkFont(size=22, weight="bold")).pack()
        ctk.CTkLabel(card, text="Your study life, organized.",
                     text_color=COLORS["muted"]).pack(pady=(0, 6))

        self.tabs = ctk.CTkTabview(card, width=380, height=415, fg_color="#F9FAFB",
                                   segmented_button_selected_color=COLORS["primary"])
        self.tabs.pack(padx=24, pady=(0, 24))
        self.tabs.add("Login")
        self.tabs.add("Register")
        self.build_login_tab(self.tabs.tab("Login"))
        self.build_register_tab(self.tabs.tab("Register"))

    # ---------- Login tab ----------
    def build_login_tab(self, tab):
        self.login_email = self.make_entry(tab, "Student ID or Email")
        self.login_password = self.make_entry(tab, "Password", hide=True)
        self.login_password.bind("<Return>", lambda event: self.do_login())
        self.login_message = ctk.CTkLabel(tab, text="", text_color=COLORS["danger"])
        self.login_message.pack(pady=6)
        make_button(tab, "Login", self.do_login, width=300).pack(pady=4)
        # Forgot password: tell the student where to write (the email is clickable).
        ctk.CTkLabel(tab, text="Forgot your password? Email us to contact:",
                     text_color=COLORS["muted"], font=ctk.CTkFont(size=11)).pack(pady=(8, 0))
        email_link = ctk.CTkLabel(tab, text=SUPPORT_EMAIL, text_color=COLORS["primary"], cursor="hand2",
                                  font=ctk.CTkFont(size=12, weight="bold", underline=True))
        email_link.pack(pady=(0, 8))
        email_link.bind("<Button-1>", lambda event: self.open_support_mail())

    def open_support_mail(self):
        """Open the student's mail program with the support address already filled in."""
        try:
            webbrowser.open(f"mailto:{SUPPORT_EMAIL}?subject=Password%20reset%20request")
        except Exception:
            pass

    def do_login(self):
        email = self.login_email.get()
        password = self.login_password.get()
        if not email.strip() or not password:
            self.login_message.configure(text="Please enter email and password.")
            return
        try:
            ok, result = auth.login_user(email, password)
        except Error as error:
            self.login_message.configure(text=f"Cannot reach the server: {error}")
            return
        if not ok:
            self.login_message.configure(text=result)
            return
        session.set_user(result)
        self.on_login()

    # ---------- Register tab ----------
    def build_register_tab(self, tab):
        self.reg_name = self.make_entry(tab, "Full name (e.g. Md Rahim Uddin)")
        self.reg_email = self.make_entry(tab, "Email")

        row1 = ctk.CTkFrame(tab, fg_color="transparent")
        row1.pack(pady=6)
        self.reg_student_id = ctk.CTkEntry(row1, placeholder_text="Student ID", width=145, height=36)
        self.reg_student_id.pack(side="left", padx=(0, 10))
        self.reg_intake = ctk.CTkEntry(row1, placeholder_text="Intake (e.g. 52)", width=145, height=36)
        self.reg_intake.pack(side="left")

        row2 = ctk.CTkFrame(tab, fg_color="transparent")
        row2.pack(pady=6)
        self.reg_department = ctk.CTkOptionMenu(row2, values=["Select department"] + DEPARTMENTS,
                                                width=145, height=36)
        self.reg_department.pack(side="left", padx=(0, 10))
        self.reg_section = ctk.CTkEntry(row2, placeholder_text="Section (optional)", width=145, height=36)
        self.reg_section.pack(side="left")

        row3 = ctk.CTkFrame(tab, fg_color="transparent")
        row3.pack(pady=6)
        self.reg_password = ctk.CTkEntry(row3, placeholder_text="Password", show="*", width=145, height=36)
        self.reg_password.pack(side="left", padx=(0, 10))
        self.reg_confirm = ctk.CTkEntry(row3, placeholder_text="Confirm", show="*", width=145, height=36)
        self.reg_confirm.pack(side="left")

        self.reg_message = ctk.CTkLabel(tab, text="", text_color=COLORS["danger"], wraplength=300)
        self.reg_message.pack(pady=4)
        make_button(tab, "Create account", self.do_register, width=300).pack()

    def do_register(self):
        if self.reg_password.get() != self.reg_confirm.get():
            self.reg_message.configure(text="Passwords do not match.")
            return
        try:
            ok, message = auth.register_user(
                self.reg_name.get(), self.reg_student_id.get(), self.reg_email.get(), self.reg_password.get(),
                self.reg_department.get(), self.reg_intake.get(), self.reg_section.get())
        except Error as error:
            self.reg_message.configure(text=f"Database error: {error}")
            return
        if ok:
            self.login_email.delete(0, "end")
            self.login_email.insert(0, self.reg_student_id.get().strip().upper())
            self.tabs.set("Login")
            self.login_message.configure(text=message, text_color=COLORS["success"])
        else:
            self.reg_message.configure(text=message)

    def make_entry(self, parent, placeholder, hide=False):
        entry = ctk.CTkEntry(parent, placeholder_text=placeholder, width=300, height=36,
                             show="*" if hide else "")
        entry.pack(pady=6)
        return entry
