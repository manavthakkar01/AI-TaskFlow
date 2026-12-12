
import sqlite3
import hashlib
import secrets
import hmac
from pathlib import Path

DB_PATH = Path(__file__).parent / "tickets.db"


def connect_db():
    return sqlite3.connect(DB_PATH)


def create_users_table():
    con = connect_db()

    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    con.commit()
    con.close()


def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200000
    ).hex()

    return password_hash, salt


def register_user(name, email, password):
    create_users_table()

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:
        return False, "All fields are required."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    password_hash, salt = hash_password(password)

    try:
        con = connect_db()

        con.execute("""
            INSERT INTO users (name, email, password_hash, salt)
            VALUES (?, ?, ?, ?)
        """, (name, email, password_hash, salt))

        con.commit()
        con.close()

        return True, "Registration successful! Please log in."

    except sqlite3.IntegrityError:
        return False, "This email is already registered."

    except sqlite3.Error:
        return False, "Registration failed. Please try again."


def login_user(email, password):
    create_users_table()

    email = email.strip().lower()

    con = connect_db()

    user = con.execute("""
        SELECT id, name, email, password_hash, salt
        FROM users
        WHERE email = ?
    """, (email,)).fetchone()

    con.close()

    if not user:
        return False, None, "Invalid email or password."

    user_id, name, email, stored_hash, salt = user

    entered_hash, _ = hash_password(password, salt)

    if not hmac.compare_digest(entered_hash, stored_hash):
        return False, None, "Invalid email or password."

    return True, {
        "id": user_id,
        "name": name,
        "email": email
    }, "Login successful."


def get_registered_users_count():
    create_users_table()

    con = connect_db()

    count = con.execute(
        "SELECT COUNT(*) FROM users"
    ).fetchone()[0]

    con.close()

    return count
