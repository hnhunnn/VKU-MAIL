from typing import List

from pydantic import BaseModel, Field


class FetchEmailsRequest(BaseModel):
    session_token: str = Field(min_length=1)
    limit: int = Field(default=50, ge=1, le=100)
    days: int = Field(default=7, ge=1, le=30)


class EmailInfo(BaseModel):
    imap_id: str
    subject: str
    time: str
    label: str
    confidence: float
    deadline: List[str]
    money: List[str]
    gmail_link: str
    sender_name: str = ""
    sender_email: str = ""
    avatar_url: str = ""


class FetchEmailsResponse(BaseModel):
    emails: List[EmailInfo]


class FetchEmailBodyRequest(BaseModel):
    session_token: str = Field(min_length=1)
    imap_id: str = Field(min_length=1)


class FetchEmailBodyResponse(BaseModel):
    imap_id: str
    body: str
