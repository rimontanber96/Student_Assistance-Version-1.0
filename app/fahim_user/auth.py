# auth.py - MODULE 1 logic: register, login, password hashing.
# Passwords are NEVER stored as plain text. We store a salted PBKDF2 hash.

import hashlib
import hmac
import os
import re

from mysql.connector import IntegrityError

from app.core.config import DEPARTMENTS
from app.core.db_connection import execute, fetch_one, insert

ITERATIONS = 100000
EMAIL_PATTERN = re.compile(r"^[\w.+-]+@[\w-]+\.[\w.-]+$")
INTAKE_PATTERN = re.compile(r"^[\w -]{1,20}$")
STUDENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9-]{4,20}$")


def hash_password(password):
    salt = os.urandom(16)  # random salt: same password gives different hashes
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return salt.hex() + ":" + digest.hex()


def check_password(password, stored_hash):
    salt_hex, digest_hex = stored_hash.split(":")
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), ITERATIONS
    )
    return hmac.compare_digest(digest.hex(), digest_hex)


def password_problem(password):
    """Return a message if the password is weak, otherwise None."""
    if len(password) < 6:
        return "Password must be at least 6 characters."
    return None


def profile_problem(department, intake, section):
    """Check department / intake / section. Returns a message or None."""
    if department not in DEPARTMENTS:
        return "Please select your department."
    if not INTAKE_PATTERN.match(intake.strip()):
        return "Please enter your intake (for example 52 or Spring 2024)."
    if len(section.strip()) > 20:
        return "Section is too long (maximum 20 characters)."
    return None


def student_id_problem(student_id):
    """Student ID: 4-20 letters, numbers or '-'. Returns a message or None."""
    if not STUDENT_ID_PATTERN.match(student_id.strip()):
        return "Student ID must be 4-20 letters or numbers (no spaces)."
    return None


def register_user(full_name, student_id, email, password, department, intake, section):
    """Returns (True/False, message)."""
    full_name = full_name.strip()
    student_id = student_id.strip().upper()
    email = email.strip().lower()
    if len(full_name) < 3:
        return False, "Full name must be at least 3 characters."
    problem = student_id_problem(student_id)
    if problem:
        return False, problem
    if not EMAIL_PATTERN.match(email):
        return False, "Please enter a valid email address."
    problem = profile_problem(department, intake, section)
    if problem:
        return False, problem
    problem = password_problem(password)
    if problem:
        return False, problem

    # Tell the user exactly which value is already used
    existing = fetch_one("SELECT email, student_id FROM users WHERE email = %s OR student_id = %s",
                         (email, student_id))
    if existing:
        if existing["email"] == email:
            return False, "This email is already registered."
        return False, "This Student ID is already registered."
    try:
        insert(
            "INSERT INTO users (full_name, student_id, email, password_hash, department, intake, section) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (full_name, student_id, email, hash_password(password), department, intake.strip(), section.strip()),
        )
    except IntegrityError:
        return False, "This Student ID or email is already registered."
    return True, "Registration successful. You can log in with your Student ID or email."


def login_user(identifier, password):
    """Log in with Student ID OR email. Returns (True, user_dict) or (False, error_message)."""
    identifier = identifier.strip()
    user = fetch_one("SELECT * FROM users WHERE email = %s OR student_id = %s",
                     (identifier.lower(), identifier.upper()))
    if user is None or not check_password(password, user["password_hash"]):
        return False, "Wrong Student ID / email or password."
    if not user["is_active"]:
        return False, "Your account is deactivated. Please contact the admin."
    del user["password_hash"]  # never keep the hash in memory
    return True, user


def change_password(user_id, old_password, new_password):
    """Returns (True/False, message)."""
    row = fetch_one("SELECT password_hash FROM users WHERE id = %s", (user_id,))
    if row is None or not check_password(old_password, row["password_hash"]):
        return False, "Old password is incorrect."
    problem = password_problem(new_password)
    if problem:
        return False, problem
    execute(
        "UPDATE users SET password_hash = %s WHERE id = %s",
        (hash_password(new_password), user_id),
    )
    return True, "Password changed successfully."
