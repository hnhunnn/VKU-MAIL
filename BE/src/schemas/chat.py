from typing import List, Optional

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    session_token: str = Field(min_length=1)
    message: str = Field(min_length=1, max_length=2000)
    focus_imap_id: Optional[str] = None


class ChatEmailItem(BaseModel):
    imap_id: str
    subject: str
    label: str
    time: str
    sender_name: str = ""
    sender_email: str = ""


class ChatEmailListRequest(BaseModel):
    session_token: str = Field(min_length=1)
    days: int = Field(default=7, ge=1, le=30)


class ChatEmailListResponse(BaseModel):
    emails: List[ChatEmailItem] = []
    days: int = 7


class ChatSource(BaseModel):
    imap_id: str
    subject: str
    label: str
    time: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[ChatSource] = []
    mode: str = "metadata"
    pickable_emails: List[ChatEmailItem] = []


class ChatStatusResponse(BaseModel):
    configured: bool
    model: str


class ChatEmailDraft(BaseModel):
    to_email: str = ""
    to_name: str = ""
    subject: str
    body: str


class ChatComposeDraftRequest(BaseModel):
    session_token: str = Field(min_length=1)
    instruction: str = Field(min_length=1, max_length=2000)
    reply_to_imap_id: Optional[str] = None
    previous_draft: Optional[ChatEmailDraft] = None


class ChatComposeDraftResponse(BaseModel):
    summary: str
    draft: ChatEmailDraft


class ChatCalendarDraft(BaseModel):
    title: str
    description: str = ""
    start: str
    end: str = ""
    all_day: bool = True


class ChatCalendarDraftRequest(BaseModel):
    session_token: str = Field(min_length=1)
    instruction: str = Field(min_length=1, max_length=2000)
    focus_imap_id: Optional[str] = None
    previous_draft: Optional[ChatCalendarDraft] = None


class ChatCalendarDraftResponse(BaseModel):
    summary: str
    draft: ChatCalendarDraft
    calendar_connected: bool = False
