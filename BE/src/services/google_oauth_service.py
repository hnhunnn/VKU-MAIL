import logging
import os
import secrets
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from src.config.settings import Settings

os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

OAUTH_STATE_PREFIX = "vku:"
LOGIN_STATE_PREFIX = f"{OAUTH_STATE_PREFIX}login:"
logger = logging.getLogger(__name__)

_PENDING_LOGIN: Dict[str, Dict[str, str]] = {}


def live_settings() -> Settings:
    return Settings()


def is_google_oauth_configured() -> bool:
    current = live_settings()
    return bool(current.google_client_id and current.google_client_secret)


def calendar_scopes() -> list[str]:
    current = live_settings()
    return [scope.strip() for scope in current.google_calendar_scopes.split(",") if scope.strip()]


def login_scopes() -> list[str]:
    current = live_settings()
    return [scope.strip() for scope in current.google_login_scopes.split(",") if scope.strip()]


def _client_config() -> Dict[str, Any]:
    current = live_settings()
    redirect_uris = {
        current.google_redirect_uri,
        current.google_login_redirect_uri,
    }
    return {
        "web": {
            "client_id": current.google_client_id,
            "client_secret": current.google_client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [uri for uri in redirect_uris if uri],
        }
    }


def build_oauth_state(session_token: str) -> str:
    return f"{OAUTH_STATE_PREFIX}{session_token}"


def build_login_oauth_state(nonce: str) -> str:
    return f"{LOGIN_STATE_PREFIX}{nonce}"


def parse_calendar_oauth_state(state: str) -> Optional[str]:
    if not state or not state.startswith(OAUTH_STATE_PREFIX):
        return None
    payload = state[len(OAUTH_STATE_PREFIX) :]
    if payload.startswith("login:"):
        return None
    return payload or None


def parse_login_oauth_state(state: str) -> Optional[str]:
    if not state or not state.startswith(LOGIN_STATE_PREFIX):
        return None
    return state[len(LOGIN_STATE_PREFIX) :] or None


def register_pending_login(nonce: str, code_verifier: str) -> None:
    _PENDING_LOGIN[nonce] = {"code_verifier": code_verifier}


def pop_pending_login(nonce: str) -> Dict[str, str]:
    return _PENDING_LOGIN.pop(nonce, {})


def create_authorization_url(session_token: str) -> Tuple[str, Optional[str]]:
    current = live_settings()
    flow = Flow.from_client_config(
        _client_config(),
        scopes=calendar_scopes(),
        redirect_uri=current.google_redirect_uri,
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=build_oauth_state(session_token),
    )
    return auth_url, getattr(flow, "code_verifier", None)


def oauth_redirect_uri() -> str:
    """Single redirect URI shared by login + calendar (must match Google Console)."""
    current = live_settings()
    return current.google_redirect_uri


def create_login_authorization_url(nonce: str) -> Tuple[str, Optional[str]]:
    current = live_settings()
    flow = Flow.from_client_config(
        _client_config(),
        scopes=login_scopes(),
        redirect_uri=oauth_redirect_uri(),
    )
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=build_login_oauth_state(nonce),
    )
    return auth_url, getattr(flow, "code_verifier", None) or ""


def exchange_code_for_token(
    code: str,
    authorization_response: str = "",
    code_verifier: str = "",
    *,
    scopes: Optional[list[str]] = None,
    redirect_uri: Optional[str] = None,
) -> Dict[str, Any]:
    current = live_settings()
    use_scopes = scopes or calendar_scopes()
    use_redirect = redirect_uri or current.google_redirect_uri
    flow = Flow.from_client_config(
        _client_config(),
        scopes=use_scopes,
        redirect_uri=use_redirect,
    )
    if code_verifier:
        flow.code_verifier = code_verifier
    try:
        if authorization_response:
            flow.fetch_token(authorization_response=authorization_response)
        else:
            flow.fetch_token(code=code)
    except Exception as exc:
        logger.exception("Google OAuth token exchange failed")
        raise ValueError(f"OAuth token exchange failed: {exc}") from exc

    credentials = flow.credentials
    if not credentials or not credentials.token:
        raise ValueError("OAuth token exchange returned empty credentials.")
    return credentials_to_store(credentials, use_scopes)


def fetch_google_user_email(oauth_data: Dict[str, Any]) -> str:
    credentials, _ = refresh_credentials_if_needed(oauth_data)
    response = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {credentials.token}"},
        timeout=15,
    )
    response.raise_for_status()
    email = response.json().get("email")
    if not email:
        raise ValueError("Google account has no email address.")
    return str(email)


def oauth_error_redirect(frontend: str, reason: str, detail: str = "") -> str:
    base = f"{frontend.rstrip('/')}/?calendar=error&reason={quote(reason)}"
    if detail:
        return f"{base}&detail={quote(detail)}"
    return base


def login_error_redirect(frontend: str, reason: str, detail: str = "") -> str:
    base = f"{frontend.rstrip('/')}/?login=error&reason={quote(reason)}"
    if detail:
        return f"{base}&detail={quote(detail)}"
    return base


def login_success_redirect(frontend: str, session_token: str) -> str:
    return f"{frontend.rstrip('/')}/?login=success&session_token={quote(session_token)}"


def credentials_to_store(credentials: Credentials, scopes: Optional[list[str]] = None) -> Dict[str, Any]:
    return {
        "token": credentials.token,
        "refresh_token": credentials.refresh_token,
        "token_uri": credentials.token_uri,
        "client_id": credentials.client_id,
        "client_secret": credentials.client_secret,
        "scopes": list(credentials.scopes or scopes or calendar_scopes()),
        "expiry": credentials.expiry.isoformat() if credentials.expiry else None,
    }


def store_to_credentials(data: Dict[str, Any]) -> Credentials:
    expiry = None
    if data.get("expiry"):
        from datetime import datetime

        expiry = datetime.fromisoformat(data["expiry"])
    return Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes"),
        expiry=expiry,
    )


def refresh_credentials_if_needed(oauth_data: Dict[str, Any]) -> Tuple[Credentials, bool]:
    credentials = store_to_credentials(oauth_data)
    refreshed = False
    if credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
        refreshed = True
    return credentials, refreshed


def new_login_nonce() -> str:
    return secrets.token_urlsafe(16)
