from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SessionRequest(BaseModel):
    session_token: str


class OAuthStartRequest(SessionRequest):
    pass


class OAuthStartResponse(BaseModel):
    auth_url: str


class CalendarStatusResponse(BaseModel):
    connected: bool
    email: Optional[str] = None
    last_synced_at: Optional[str] = None
    configured: bool = True


class CalendarEventItem(BaseModel):
    id: str
    title: str
    description: str = ""
    start: str
    end: str
    all_day: bool = False
    source: Literal["google", "email"] = "google"
    sender: str = ""
    gmail_link: str = ""


class EmailDeadlineInput(BaseModel):
    subject: str
    deadline: str
    sender_name: str = ""
    sender_email: str = ""
    gmail_link: str = ""


class SyncCalendarRequest(SessionRequest):
    emails: List[EmailDeadlineInput] = Field(default_factory=list)


class SyncCalendarResponse(BaseModel):
    events: List[CalendarEventItem]
    pushed_count: int = 0
    pulled_count: int = 0
    last_synced_at: Optional[str] = None


class ListEventsRequest(SessionRequest):
    days: int = 90


class ListEventsResponse(BaseModel):
    events: List[CalendarEventItem]


class CreateEventRequest(SessionRequest):
    title: str
    description: str = ""
    start: str
    end: str = ""
    all_day: bool = True


class UpdateEventRequest(SessionRequest):
    event_id: str
    title: Optional[str] = None
    description: Optional[str] = None
    start: Optional[str] = None
    end: Optional[str] = None
    all_day: Optional[bool] = None


class DeleteEventRequest(SessionRequest):
    event_id: str


class MutationResponse(BaseModel):
    ok: bool = True
    event: Optional[CalendarEventItem] = None
