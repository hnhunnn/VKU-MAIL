import secrets
from typing import Any, Dict, Optional, Tuple

from src.services.email_service import verify_login

_SESSION_STORE: Dict[str, Dict[str, Any]] = {}


def _normalize_app_password(app_password: str) -> str:
    return app_password.replace(" ", "").strip()


def _new_session(email: str, app_password: str) -> Dict[str, Any]:
    return {
        "email": email,
        "gmail_app_password": app_password,
        "google_oauth": None,
        "synced_deadline_keys": {},
        "last_synced_at": None,
    }


def login_with_app_password(email: str, app_password: str) -> Tuple[bool, str, Optional[str]]:
    normalized_password = _normalize_app_password(app_password)
    ok, message = verify_login(email.strip(), normalized_password)
    if not ok:
        return False, message, None

    session_token = secrets.token_urlsafe(32)
    _SESSION_STORE[session_token] = _new_session(email, app_password)
    return True, "Login success.", session_token


def logout_account(session_token: str) -> None:
    _SESSION_STORE.pop(session_token, None)


def get_session_credentials(session_token: str) -> Optional[Dict[str, Any]]:
    return _SESSION_STORE.get(session_token)


def require_session(session_token: str) -> Dict[str, Any]:
    session = get_session_credentials(session_token)
    if session is None:
        raise ValueError("Session expired. Please login again.")
    return session


def attach_google_oauth(session_token: str, oauth_data: Dict[str, Any]) -> None:
    session = require_session(session_token)
    session["google_oauth"] = oauth_data
