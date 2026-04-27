import hashlib
import os
import secrets
import sqlite3
from pathlib import Path
from typing import Dict, Optional, Tuple

from src.services.email_service import verify_login

_SESSION_STORE: Dict[str, Dict[str, str]] = {}


def _db_path() -> Path:
    base_dir = Path(__file__).resolve().parents[2]
    data_dir = base_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir / "users.db"


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_table() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                full_name TEXT,
                student_id TEXT,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL,
                gmail_app_password TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _hash_password(password: str, salt: str) -> str:
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 120000)
    return derived.hex()


def register_account(
    email: str,
    account_password: str,
    gmail_app_password: str,
    full_name: str = "",
    student_id: str = "",
) -> Tuple[bool, str]:
    _ensure_table()
    ok, message = verify_login(email, gmail_app_password)
    if not ok:
        return False, message

    salt = secrets.token_hex(16)
    password_hash = _hash_password(account_password, salt)

    try:
        with _get_conn() as conn:
            conn.execute(
                """
                INSERT INTO users (email, full_name, student_id, password_hash, salt, gmail_app_password)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (email, full_name, student_id, password_hash, salt, gmail_app_password),
            )
            conn.commit()
        return True, "Register success."
    except sqlite3.IntegrityError:
        return False, "Account already exists."


def login_account(email: str, account_password: str) -> Tuple[bool, str, Optional[str]]:
    _ensure_table()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT email, password_hash, salt, gmail_app_password FROM users WHERE email = ?",
            (email,),
        ).fetchone()

    if row is None:
        return False, "Account not found.", None

    expected_hash = _hash_password(account_password, row["salt"])
    if not secrets.compare_digest(expected_hash, row["password_hash"]):
        return False, "Invalid account password.", None

    session_token = secrets.token_urlsafe(32)
    _SESSION_STORE[session_token] = {
        "email": row["email"],
        "gmail_app_password": row["gmail_app_password"],
    }
    return True, "Login success.", session_token


def logout_account(session_token: str) -> None:
    _SESSION_STORE.pop(session_token, None)


def get_session_credentials(session_token: str) -> Optional[Dict[str, str]]:
    return _SESSION_STORE.get(session_token)
