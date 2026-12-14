"""Create or update a system user from the command line.

Usage:
    python create_user.py
"""
from getpass import getpass

import mysql.connector
from werkzeug.security import generate_password_hash

from app import DB_CONFIG


def main():
    employee_id = input("Employee ID: ").strip()
    full_name = input("Full name: ").strip()
    role = input("Role [agent/manager] (default: agent): ").strip() or "agent"
    password = getpass("Password: ").strip()

    if not employee_id or not full_name or not password:
        raise SystemExit("Employee ID, full name and password are all required.")
    if role not in ("agent", "manager"):
        raise SystemExit("Role must be 'agent' or 'manager'.")

    conn = mysql.connector.connect(**DB_CONFIG)
    cur = conn.cursor()
    cur.execute(
        """
        INSERT INTO users (employee_id, password_hash, full_name, role)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            password_hash = VALUES(password_hash),
            full_name = VALUES(full_name),
            role = VALUES(role)
        """,
        (employee_id, generate_password_hash(password), full_name, role),
    )
    conn.commit()
    cur.close()
    conn.close()
    print(f"User {employee_id} ({full_name}) saved.")


if __name__ == "__main__":
    main()
