import asyncio
import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from src.schemas.auth import (
    GoogleOAuthConfigResponse,
    GoogleOAuthStartResponse,
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    LogoutResponse,
    ValidateSessionResponse,
)
from src.services.account_service import (
    get_session_credentials,
    login_with_app_password,
    logout_account,
)
from src.services.google_oauth_service import (
    create_login_authorization_url,
    is_google_oauth_configured,
    new_login_nonce,
    oauth_redirect_uri,
    register_pending_login,
)
from src.services.oauth_callback_handler import handle_google_oauth_callback

router = APIRouter(tags=["auth"])
logger = logging.getLogger(__name__)


def _configured_or_503() -> None:
    if not is_google_oauth_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "Google OAuth is not configured. "
                "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in BE/.env"
            ),
        )


@router.get("/auth/google/config", response_model=GoogleOAuthConfigResponse)
def google_auth_config() -> GoogleOAuthConfigResponse:
    return GoogleOAuthConfigResponse(configured=is_google_oauth_configured())


@router.post("/auth/google/start", response_model=GoogleOAuthStartResponse)
def start_google_login() -> GoogleOAuthStartResponse:
    _configured_or_503()
    nonce = new_login_nonce()
    auth_url, code_verifier = create_login_authorization_url(nonce)
    register_pending_login(nonce, code_verifier or "")
    logger.info("Google login OAuth started (redirect_uri=%s)", oauth_redirect_uri())
    return GoogleOAuthStartResponse(auth_url=auth_url)


@router.get("/auth/google/callback")
def google_login_callback(request: Request, code: str = "", state: str = "") -> RedirectResponse:
    """Legacy alias — login now uses the same redirect URI as calendar OAuth."""
    _configured_or_503()
    return handle_google_oauth_callback(request, code, state)


@router.post("/auth/login", response_model=LoginResponse)
async def login(payload: LoginRequest) -> LoginResponse:
    ok, message, session_token = await asyncio.to_thread(
        login_with_app_password,
        payload.email,
        payload.app_password,
    )
    if not ok:
        raise HTTPException(status_code=401, detail=message)
    return LoginResponse(success=True, message=message, session_token=session_token or "")


@router.post("/auth/logout", response_model=LogoutResponse)
def logout(payload: LogoutRequest) -> LogoutResponse:
    logout_account(payload.session_token)
    return LogoutResponse(success=True, message="Logout success.")


@router.post("/auth/validate", response_model=ValidateSessionResponse)
def validate_session(payload: LogoutRequest) -> ValidateSessionResponse:
    creds = get_session_credentials(payload.session_token)
    if creds is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")
    return ValidateSessionResponse(valid=True, email=creds["email"])
