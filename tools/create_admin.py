# create_admin.py - run once to create the first admin account:
#     python create_admin.py

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from getpass import getpass

from mysql.connector import Error, IntegrityError

from app.fahim_user.auth import EMAIL_PATTERN, hash_password, password_problem
from app.core.db_connection import insert

name = input("Admin full name: ").strip()
email = input("Admin email: ").strip().lower()
password = getpass("Password (min 6 characters): ")

if len(name) < 3 or not EMAIL_PATTERN.match(email) or password_problem(password):
    print("Invalid input. Please try again.")
else:
    try:
        insert(
            "INSERT INTO users (full_name, email, password_hash, role) "
            "VALUES (%s, %s, %s, 'admin')",
            (name, email, hash_password(password)),
        )
        print("Admin account created. You can now log in.")
    except IntegrityError:
        print("That email already exists.")
    except Error as error:
        print("Database error:", error)
