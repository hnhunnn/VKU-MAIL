from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class ComposePreviewRequest(BaseModel):
    template_key: str
    lecturer_email: EmailStr
    lecturer_name: str = ""
    student_name: str = Field(min_length=1)
    student_id: str = ""
    home_class: str = ""
    course_name: str = ""
    class_module: str = ""
    reason: str = ""


class ComposePreviewResponse(BaseModel):
    to: EmailStr
    subject: str
    body: str


class SendEmailRequest(BaseModel):
    email: EmailStr
    app_password: str = Field(min_length=1)
    to_email: EmailStr
    subject: str
    body: str
    attachment_name: Optional[str] = None
    attachment_base64: Optional[str] = None


class SendEmailResponse(BaseModel):
    success: bool
    message: str
