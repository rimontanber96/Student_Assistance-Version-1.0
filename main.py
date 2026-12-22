# main.py - start the application:  python main.py

import logging
import os
import sys
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.core import session, settings
from app.core.config import APP_NAME, UI_SCALE
from app.fahim_user.login_screen import LoginScreen
from app.core.main_app import MainApp

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")
ctk.set_widget_scaling(UI_SCALE)    # bigger interface (change UI_SCALE in config.py)
ctk.set_window_scaling(UI_SCALE)


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("1280x760")
        self.minsize(1000, 640)
        self.after(50, self.try_maximize)
        self.screen = None
        self.show_login()

    def report_callback_exception(self, kind, error, trace):
        logging.error("Unexpected error", exc_info=(kind, error, trace))
        messagebox.showerror("Error", f"Something went wrong: {error}\n\nDetails: {settings.DATA_FOLDER}")

    def try_maximize(self):
        try:
            self.state("zoomed")          # Windows: start maximized
        except Exception:
            pass

    def switch_to(self, new_screen):
        if self.screen is not None:
            self.screen.destroy()
        self.screen = new_screen
        self.screen.pack(fill="both", expand=True)

    def show_login(self):
        session.clear()
        self.switch_to(LoginScreen(self, on_login=self.show_main))

    def show_main(self):
        self.switch_to(MainApp(self, on_logout=self.show_login))


def choose_settings():
    """First run (or --setup): import the settings file given by the administrator."""
    root = ctk.CTk()
    root.withdraw()
    messagebox.showinfo(APP_NAME, "Select the database settings file (.env) from your administrator.")
    path = filedialog.askopenfilename(title="Database settings file")
    problem = settings.import_settings(path) if path else "No file was selected."
    if problem:
        messagebox.showerror(APP_NAME, problem)
    else:
        messagebox.showinfo(APP_NAME, "Settings saved. Please start the application again.")
    root.destroy()


if __name__ == "__main__":
    settings.start_logging()
    if os.name == "nt":  # lets the installer detect that the app is running
        import ctypes
        mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "StudentAssistanceMutex")
    try:
        if "--setup" in sys.argv or not os.path.exists(settings.settings_file()):
            choose_settings()
        else:
            App().mainloop()
    except Exception as error:
        logging.exception("Startup failed")
        messagebox.showerror(APP_NAME, f"The application could not start: {error}")
