# test_connection.py - run this to check that Python can reach MySQL.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mysql.connector import Error

from app.core.db_connection import fetch_one

try:
    row = fetch_one("SELECT VERSION() AS version, DATABASE() AS db")
    print("SUCCESS: connected to MySQL", row["version"], "- database:", row["db"])
except Error as error:
    print("FAILED:", error)
