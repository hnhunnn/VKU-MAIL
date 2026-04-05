from fastapi import APIRouter, HTTPException

from src.schemas.auth import LoginRequest, LoginResponse
from src.services.email_service import verify_login

router = APIRouter(tags=["auth"])


@router.post("/auth/login", response_model=LoginResponse)
def login(payload: LoginRequest) -> LoginResponse:
    ok, message = verify_login(payload.email, payload.app_password)
    if not ok:
        raise HTTPException(status_code=401, detail=message)
    return LoginResponse(success=True, message=message)
