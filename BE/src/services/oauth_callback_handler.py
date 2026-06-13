import logging

from fastapi import Request
from fastapi.responses import RedirectResponse

from src.services.account_service import attach_google_oauth, login_with_google_oauth, require_session
from src.services.session_store import persist_session
from src.services.google_oauth_service import (
    calendar_scopes,
    exchange_code_for_token,
    fetch_google_user_email,
    live_settings,
    login_error_redirect,
    login_scopes,
    login_success_redirect,
    oauth_error_redirect,
    oauth_redirect_uri,
    parse_calendar_oauth_state,
    parse_login_oauth_state,
    pop_pending_login,
)

logger = logging.getLogger(__name__)


def handle_google_oauth_callback(request: Request, code: str = "", state: str = "") -> RedirectResponse:
    frontend = live_settings().google_frontend_url
    callback_url = str(request.url)
    redirect_uri = oauth_redirect_uri()

    login_nonce = parse_login_oauth_state(state)
    if login_nonce:
        try:
            if not code:
                return RedirectResponse(login_error_redirect(frontend, "invalid_state"))

            pending = pop_pending_login(login_nonce)
            oauth_data = exchange_code_for_token(
                code,
                callback_url,
                pending.get("code_verifier", ""),
                scopes=login_scopes(),
                redirect_uri=redirect_uri,
            )
            user_email = fetch_google_user_email(oauth_data)
            session_token = login_with_google_oauth(user_email, oauth_data)
            return RedirectResponse(login_success_redirect(frontend, session_token))
        except ValueError as exc:
            logger.warning("Google login callback rejected: %s", exc)
            return RedirectResponse(login_error_redirect(frontend, "oauth_failed", str(exc)))
        except Exception as exc:
            logger.exception("Google login callback failed")
            return RedirectResponse(login_error_redirect(frontend, "oauth_failed", str(exc)))

    try:
        session_token = parse_calendar_oauth_state(state)
        if not session_token or not code:
            return RedirectResponse(oauth_error_redirect(frontend, "invalid_state"))

        session = require_session(session_token)
        code_verifier = session.pop("oauth_code_verifier", "") or ""
        persist_session(session_token, session)
        oauth_data = exchange_code_for_token(
            code,
            callback_url,
            code_verifier,
            scopes=calendar_scopes(),
            redirect_uri=redirect_uri,
        )
        attach_google_oauth(session_token, oauth_data)
        return RedirectResponse(f"{frontend.rstrip('/')}/?calendar=connected")
    except ValueError as exc:
        logger.warning("OAuth callback rejected: %s", exc)
        return RedirectResponse(oauth_error_redirect(frontend, "oauth_failed", str(exc)))
    except Exception as exc:
        logger.exception("OAuth callback failed")
        return RedirectResponse(oauth_error_redirect(frontend, "oauth_failed", str(exc)))
