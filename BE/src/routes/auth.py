from fastapi import APIRouter, HTTPException

from src.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    LogoutResponse,
    ValidateSessionResponse,
)
from src.services.account_service import get_session_credentials, login_with_app_password, logout_account

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    ok, message, session_token = login_with_app_password(
        email=payload.email,
        app_password=payload.app_password,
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
