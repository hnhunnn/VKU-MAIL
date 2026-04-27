from fastapi import APIRouter, HTTPException

from src.schemas.auth import (
    LoginRequest,
    LoginResponse,
    LogoutRequest,
    LogoutResponse,
    RegisterRequest,
    RegisterResponse,
)
from src.services.account_service import login_account, logout_account, register_account

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=RegisterResponse)
def register(payload: RegisterRequest) -> RegisterResponse:
    ok, message = register_account(
        email=payload.email,
        account_password=payload.account_password,
        gmail_app_password=payload.gmail_app_password,
        full_name=payload.full_name,
        student_id=payload.student_id,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    return RegisterResponse(success=True, message=message)


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    ok, message, session_token = login_account(
        email=payload.email,
        account_password=payload.account_password,
    )
    if not ok:
        raise HTTPException(status_code=401, detail=message)
    return LoginResponse(success=True, message=message, session_token=session_token or "")


@router.post("/auth/logout", response_model=LogoutResponse)
def logout(payload: LogoutRequest) -> LogoutResponse:
    logout_account(payload.session_token)
    return LogoutResponse(success=True, message="Logout success.")
