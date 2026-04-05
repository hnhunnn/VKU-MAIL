from typing import List

from pydantic import BaseModel, EmailStr, Field


class FetchEmailsRequest(BaseModel):
    email: EmailStr
    app_password: str = Field(min_length=1)
    limit: int = Field(default=5, ge=1, le=20)


class EmailInfo(BaseModel):
    subject: str
    body: str
    time: str
    label: str
    confidence: float
    deadline: List[str]
    money: List[str]
    gmail_link: str


class FetchEmailsResponse(BaseModel):
    emails: List[EmailInfo]
