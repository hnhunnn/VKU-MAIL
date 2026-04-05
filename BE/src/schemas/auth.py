from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    app_password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    success: bool
    message: str
