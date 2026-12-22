# main_app.py - the main window after login: sidebar + top bar + pages.

import customtkinter as ctk

from app.core import session
from app.fahim_user.admin import AdminPage
from app.alif_assignments.assignments import AssignmentsPage
from app.esha_academic.cgpa import CgpaPage
from app.core.config import APP_NAME
from app.esha_academic.courses import CoursesPage
from app.core.dashboard import DashboardPage
from app.alif_assignments.exams import ExamsPage
from app.aonty_studygroup.groups import GroupsPage
from app.rimon_materials.materials import MaterialsPage
from app.alif_assignments.notifications import get_notifications, show_notifications
from app.ysouf_planner.planner import TasksPage
from app.rimon_materials.posts import PostsPage
from app.fahim_user.user_profile import ProfilePage
from app.core.ui_helpers import COLORS, confirm, make_button, show_info

# (name shown in the sidebar, page class)
PAGES = [
    ("🏠  Dashboard", DashboardPage),
    ("📚  Courses", CoursesPage),
    ("🧮  CGPA Calculator", CgpaPage),
    ("📝  Assignments", AssignmentsPage),
    ("🗓  Exams", ExamsPage),
    ("📁  Study Materials", MaterialsPage),
    ("✅  To-Do Planner", TasksPage),
    ("👥  Study Groups", GroupsPage),
    ("💼  Alumni & Jobs", PostsPage),
    ("👤  Profile", ProfilePage),
]


class MainApp(ctk.CTkFrame):
    def __init__(self, parent, on_logout):
        super().__init__(parent, fg_color=COLORS["bg"])
        self.on_logout = on_logout
        self.user = session.get_user()
        self.current_page = None
        self.sidebar_buttons = {}

        self.columnconfigure(1, weight=1)   # content area grows with the window
        self.rowconfigure(0, weight=1)

        self.build_sidebar()
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        self.build_topbar(right)
        self.content = ctk.CTkFrame(right, fg_color=COLORS["bg"])
        self.content.pack(fill="both", expand=True)

        self.show_page(PAGES[0][0], PAGES[0][1])
        # Old accounts have no department/intake yet: ask them to complete the profile.
        if self.user["role"] == "student" and (not self.user["department"] or not self.user["intake"] or not self.user["student_id"]):
            self.after(400, self.ask_to_complete_profile)

    def ask_to_complete_profile(self):
        self.show_page(*PAGES[-1])   # the Profile page is the last normal page
        show_info("Please click 'Edit Profile' and add your Student ID, department and intake.\n"
                  "They are needed for section / intake / department sharing.")

    def build_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=210, fg_color=COLORS["sidebar"], corner_radius=0)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        ctk.CTkLabel(sidebar, text="🎓 Student\nAssistance", text_color="white",
                     font=ctk.CTkFont(size=20, weight="bold")).pack(pady=(24, 18))

        pages = list(PAGES)
        if session.is_admin():
            pages.append(("🛡  Admin Panel", AdminPage))
        for name, page_class in pages:
            button = ctk.CTkButton(
                sidebar, text=name, anchor="w", height=38, corner_radius=8,
                fg_color="transparent", hover_color="#1F2937", text_color="#E5E7EB",
                command=lambda n=name, c=page_class: self.show_page(n, c))
            button.pack(fill="x", padx=12, pady=2)
            self.sidebar_buttons[name] = button

        make_button(sidebar, "Logout", self.logout, "danger").pack(side="bottom", fill="x", padx=14, pady=20)

    def build_topbar(self, parent):
        bar = ctk.CTkFrame(parent, fg_color="white", height=56, corner_radius=0)
        bar.pack(fill="x")
        details = self.user["role"]
        if self.user["student_id"]:
            details += f" • ID {self.user['student_id']}"
        if self.user["department"]:
            details += f" • {self.user['department']} • Intake {self.user['intake']}"
        ctk.CTkLabel(bar, text=f"Welcome, {self.user['full_name']}  ({details})",
                     text_color=COLORS["text"], font=ctk.CTkFont(size=14, weight="bold")
                     ).pack(side="left", padx=20, pady=14)
        make_button(bar, "🔔 Notifications", lambda: show_notifications(self.user),
                    "primary", width=140).pack(side="right", padx=16)

    def show_page(self, name, page_class):
        # Creating a fresh page every time also loads fresh data from the database.
        if self.current_page is not None:
            self.current_page.destroy()
        for button_name, button in self.sidebar_buttons.items():
            is_active = button_name == name
            button.configure(fg_color=COLORS["primary"] if is_active else "transparent")
        self.current_page = page_class(self.content)
        self.current_page.pack(fill="both", expand=True)

    def logout(self):
        if confirm("Do you want to log out?"):
            self.on_logout()
