# settings.py - where settings and logs live, so updates never remove them.
import logging
import os
import shutil
import sys

from dotenv import dotenv_values

FROZEN = getattr(sys, "frozen", False)
BASE_FOLDER = (os.path.dirname(sys.executable) if FROZEN else
               os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DATA_FOLDER = os.path.join(os.getenv("LOCALAPPDATA") or os.path.expanduser("~"), "StudentAssistance")


def settings_file():
    saved = os.path.join(DATA_FOLDER, ".env")
    local = os.path.join(BASE_FOLDER, ".env")
    # Developers running from source may keep .env in the project folder
    return local if not FROZEN and os.path.exists(local) else saved


def import_settings(path):
    """Copy a settings file into AppData. Returns an error message or None."""
    try:
        values = dotenv_values(path, encoding="utf-8-sig")
        missing = [k for k in ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME") if not values.get(k)]
        if missing:
            return "These settings are missing: " + ", ".join(missing)
        if not (values.get("DB_PORT") or "3306").isdigit():
            return "DB_PORT must be a number."
        os.makedirs(DATA_FOLDER, exist_ok=True)
        shutil.copyfile(path, os.path.join(DATA_FOLDER, ".env"))
    except (OSError, UnicodeError) as error:
        return f"Cannot import the file: {error}"


def start_logging():
    try:
        os.makedirs(DATA_FOLDER, exist_ok=True)
        logging.basicConfig(filename=os.path.join(DATA_FOLDER, "app.log"),
                            format="%(asctime)s %(levelname)s %(message)s")
    except OSError:
        pass  # logging must never stop the app from starting
