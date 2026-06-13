from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    app_password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    success: bool
    message: str
    session_token: str


class LogoutRequest(BaseModel):
    session_token: str = Field(min_length=1)


class LogoutResponse(BaseModel):
    success: bool
    message: str


class ValidateSessionResponse(BaseModel):
    valid: bool
    email: str


class GoogleOAuthStartResponse(BaseModel):
    auth_url: str


class GoogleOAuthConfigResponse(BaseModel):
    configured: bool
