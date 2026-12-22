# db_connection.py
# All database access goes through this file.
# Every query uses %s placeholders (parameterized) to stop SQL injection.
#
# The program keeps ONE shared connection and re-uses it. This matters when the
# database is far away (online): opening a new connection for every query would be slow.

import os
import time

import mysql.connector
from dotenv import load_dotenv

# Settings come from the user's AppData folder (see settings.py)
from app.core.settings import BASE_FOLDER, settings_file
load_dotenv(settings_file(), encoding="utf-8-sig")

_state = {"connection": None, "last_used": 0.0}


def _is_true(name):
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes")


def get_connection():
    """Open a NEW MySQL connection using the values from .env."""
    options = {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME", "student_assistance"),
        # Online databases can be "asleep" and need a few seconds to wake up.
        "connection_timeout": int(os.getenv("DB_TIMEOUT", "15")),
        "autocommit": True,   # every statement is saved at once, so we always read fresh data
    }
    if _is_true("DB_SSL"):                      # online databases require an encrypted connection
        options["use_pure"] = True
        options["ssl_disabled"] = False
        ca_file = os.getenv("DB_SSL_CA", "").strip()
        if ca_file:                             # optional: also verify the server's certificate
            options["ssl_ca"] = ca_file
            options["ssl_verify_cert"] = True
            options["ssl_verify_identity"] = True
    return mysql.connector.connect(**options)


def close_connection():
    """Forget the shared connection (a new one is opened on the next query)."""
    connection = _state["connection"]
    _state["connection"] = None
    if connection is not None:
        try:
            connection.close()
        except mysql.connector.Error:
            pass


def _connection():
    """Return the shared connection, opening or repairing it when needed."""
    connection = _state["connection"]
    if connection is not None and time.time() - _state["last_used"] > 30:
        try:                                    # the connection was idle: check that it is still alive
            connection.ping(reconnect=True, attempts=2, delay=1)
        except mysql.connector.Error:
            close_connection()
            connection = None
    if connection is None:
        connection = get_connection()
        _state["connection"] = connection
    _state["last_used"] = time.time()
    return connection


_LOST = (mysql.connector.OperationalError, mysql.connector.InterfaceError)


def fetch_all(sql, params=()):
    """Run a SELECT and return a list of dictionaries."""
    for attempt in (1, 2):                      # if the connection was lost, try once more
        connection = _connection()
        try:
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute(sql, params)
                return cursor.fetchall()
            finally:
                cursor.close()
        except _LOST:
            close_connection()
            if attempt == 2:
                raise


def fetch_one(sql, params=()):
    """Run a SELECT and return the first row (or None)."""
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def _write(sql, params):
    """Run INSERT / UPDATE / DELETE. Returns (rows_changed, new_id)."""
    connection = _connection()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(sql, params)
            return cursor.rowcount, cursor.lastrowid
        finally:
            cursor.close()
    except _LOST:
        close_connection()
        raise


def execute(sql, params=()):
    """UPDATE or DELETE. Returns how many rows were changed."""
    return _write(sql, params)[0]


def insert(sql, params=()):
    """INSERT. Returns the id of the new row."""
    return _write(sql, params)[1]


def run_transaction(statements):
    """Run several statements together: all succeed or none do.
    statements = [(sql, params), (sql, params), ...]
    """
    connection = _connection()
    cursor = connection.cursor()
    try:
        connection.start_transaction()
        for sql, params in statements:
            cursor.execute(sql, params)
        connection.commit()
    except Exception:
        try:
            connection.rollback()               # undo everything if one statement failed
        except mysql.connector.Error:
            close_connection()
        raise
    finally:
        try:
            cursor.close()
        except mysql.connector.Error:
            pass
