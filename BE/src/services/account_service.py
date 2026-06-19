import secrets
from typing import Any, Dict, Optional, Tuple

from src.repositories import profile_repository
from src.repositories import session_repository
from src.services.email_service import verify_login
from src.services.chat_service import clear_chat_history
from src.services.profile_service import normalize_profile
from src.services.session_store import persist_session


def _normalize_app_password(app_password: str) -> str:
    return app_password.replace(" ", "").strip()


def _new_session(email: str, app_password: str) -> Dict[str, Any]:
    return {
        "email": email,
        "gmail_app_password": app_password,
        "auth_method": "app_password",
        "google_oauth": None,
        "oauth_code_verifier": "",
        "synced_deadline_keys": {},
        "last_synced_at": None,
        "inbox_cache": {"key": "", "by_id": {}},
    }


def login_with_google_oauth(email: str, oauth_data: Dict[str, Any]) -> str:
    session_token = secrets.token_urlsafe(32)
    session = _new_session(email.strip(), "")
    session["auth_method"] = "google_oauth"
    session["google_oauth"] = oauth_data
    session_repository.create_session(session_token, session)
    return session_token


def login_with_app_password(email: str, app_password: str) -> Tuple[bool, str, Optional[str]]:
    normalized_password = _normalize_app_password(app_password)
    ok, message = verify_login(email.strip(), normalized_password)
    if not ok:
        return False, message, None

    session_token = secrets.token_urlsafe(32)
    session = _new_session(email.strip(), normalized_password)
    session["auth_method"] = "app_password"
    session_repository.create_session(session_token, session)
    return True, "Login success.", session_token


def logout_account(session_token: str) -> None:
    clear_chat_history(session_token)
    session_repository.delete_session(session_token)


def get_session_credentials(session_token: str) -> Optional[Dict[str, Any]]:
    session = session_repository.get_session(session_token)
    if session is None:
        return None
    session["session_token"] = session_token
    session["student_profile"] = profile_repository.get_profile_by_email(session.get("email", ""))
    return session


def require_session(session_token: str) -> Dict[str, Any]:
    session = get_session_credentials(session_token)
    if session is None:
        raise ValueError("Session expired. Please login again.")
    return session


def attach_google_oauth(session_token: str, oauth_data: Dict[str, Any]) -> None:
    session = require_session(session_token)
    session["google_oauth"] = oauth_data
    persist_session(session_token, session)


def get_student_profile(session_token: str) -> Dict[str, str]:
    session = require_session(session_token)
    return profile_repository.get_profile_by_email(session["email"])


def update_student_profile(session_token: str, profile: Dict[str, Any]) -> Dict[str, str]:
    session = require_session(session_token)
    return profile_repository.save_profile_by_email(session["email"], normalize_profile(profile))
