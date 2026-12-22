# init_database.py - creates all tables in the database named in .env (DB_NAME).
# Use it for an ONLINE database (the database itself already exists there):
#     python init_database.py
# It is safe to run again: tables that exist are left alone.

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import os
import sys

from mysql.connector import Error

from app.core.db_connection import BASE_FOLDER, get_connection


def read_statements():
    with open(os.path.join(BASE_FOLDER, "db", "setup.sql"), encoding="utf-8") as file:
        lines = [line for line in file.read().splitlines() if not line.strip().startswith("--")]
    statements = [part.strip() for part in "\n".join(lines).split(";") if part.strip()]
    # The online database already exists, so skip CREATE DATABASE and USE.
    return [s for s in statements if not s.upper().startswith(("CREATE DATABASE", "USE "))]


def main():
    statements = read_statements()
    try:
        connection = get_connection()
    except Error as error:
        print("Cannot connect to the database:", error)
        print("Check DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME (and DB_SSL=true) in your .env file.")
        sys.exit(1)
    cursor = connection.cursor()
    for number, statement in enumerate(statements, start=1):
        try:
            cursor.execute(statement)
        except Error as error:
            print(f"FAILED at statement {number}: {statement[:70]!r}")
            print("Reason:", error)
            sys.exit(1)
    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"SUCCESS: {len(tables)} tables are ready: {', '.join(sorted(tables))}")
    connection.close()


if __name__ == "__main__":
    main()
