from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    account_password: str = Field(min_length=6)
    gmail_app_password: str = Field(min_length=1)
    full_name: str = ""
    student_id: str = ""


class RegisterResponse(BaseModel):
    success: bool
    message: str


class LoginRequest(BaseModel):
    email: EmailStr
    account_password: str = Field(min_length=6)


class LoginResponse(BaseModel):
    success: bool
    message: str
    session_token: str


class LogoutRequest(BaseModel):
    session_token: str = Field(min_length=1)


class LogoutResponse(BaseModel):
    success: bool
    message: str
