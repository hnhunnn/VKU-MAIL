from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from googleapiclient.discovery import build

from src.schemas.calendar import CalendarEventItem, EmailDeadlineInput
from src.services.session_store import maybe_persist_session
from src.services.google_oauth_service import refresh_credentials_if_needed, store_to_credentials
from src.utils.date_utils import deadline_sync_key, default_event_window, parse_deadline_to_date, to_rfc3339

VKU_SOURCE_KEY = "vku_source"
VKU_DEADLINE_KEY = "vku_deadline_key"


def _require_oauth(session: Dict[str, Any]) -> Dict[str, Any]:
    oauth = session.get("google_oauth")
    if not oauth:
        raise ValueError("Google Calendar is not connected. Please connect first.")
    return oauth


def _save_refreshed_oauth(session: Dict[str, Any], credentials, refreshed: bool) -> None:
    if refreshed:
        session["google_oauth"] = store_to_credentials(credentials)
        maybe_persist_session(session)


def _calendar_client(session: Dict[str, Any]):
    oauth = _require_oauth(session)
    credentials, refreshed = refresh_credentials_if_needed(oauth)
    _save_refreshed_oauth(session, credentials, refreshed)
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def _format_google_datetime(value: Dict[str, Any]) -> Tuple[str, str, bool]:
    if "dateTime" in value:
        return value["dateTime"], value.get("dateTime", ""), False
    day = value.get("date", "")
    return day, day, True


def _google_event_to_item(event: Dict[str, Any]) -> CalendarEventItem:
    start_raw = event.get("start", {})
    end_raw = event.get("end", {})
    start, _, all_day_start = _format_google_datetime(start_raw)
    end, _, all_day_end = _format_google_datetime(end_raw)
    props = event.get("extendedProperties", {}).get("private", {})
    source = "email" if props.get(VKU_SOURCE_KEY) == "email" else "google"
    return CalendarEventItem(
        id=event.get("id", ""),
        title=event.get("summary", "(No title)"),
        description=event.get("description", "") or "",
        start=start,
        end=end or start,
        all_day=all_day_start or all_day_end,
        source=source,
    )


def get_calendar_status(session: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "connected": bool(session.get("google_oauth")),
        "email": session.get("email"),
        "last_synced_at": session.get("last_synced_at"),
    }


def list_events(session: Dict[str, Any], days: int = 90) -> List[CalendarEventItem]:
    service = _calendar_client(session)
    start_dt, end_dt = default_event_window(days_past=7, days_future=days)

    result = (
        service.events()
        .list(
            calendarId="primary",
            timeMin=to_rfc3339(start_dt),
            timeMax=to_rfc3339(end_dt),
            singleEvents=True,
            orderBy="startTime",
            maxResults=250,
        )
        .execute()
    )
    return [_google_event_to_item(item) for item in result.get("items", [])]


def _build_all_day_body(title: str, description: str, day: date, sync_key: str) -> Dict[str, Any]:
    end_day = day + timedelta(days=1)
    return {
        "summary": title,
        "description": description,
        "start": {"date": day.isoformat()},
        "end": {"date": end_day.isoformat()},
        "extendedProperties": {
            "private": {
                VKU_SOURCE_KEY: "email",
                VKU_DEADLINE_KEY: sync_key,
            }
        },
    }


def push_email_deadlines(
    session: Dict[str, Any],
    emails: List[EmailDeadlineInput],
) -> int:
    service = _calendar_client(session)
    synced = session.setdefault("synced_deadline_keys", {})
    pushed = 0

    for mail in emails:
        for deadline_text in [mail.deadline]:
            if not deadline_text:
                continue
            sync_key = deadline_sync_key(mail.subject, deadline_text)
            if sync_key in synced:
                continue

            event_day = parse_deadline_to_date(deadline_text)
            if not event_day:
                continue

            description_parts = [
                deadline_text,
                f"From: {mail.sender_name or mail.sender_email or 'Unknown'}",
            ]
            if mail.gmail_link:
                description_parts.append(mail.gmail_link)

            body = _build_all_day_body(
                title=mail.subject,
                description="\n".join(description_parts),
                day=event_day,
                sync_key=sync_key,
            )
            created = service.events().insert(calendarId="primary", body=body).execute()
            synced[sync_key] = created.get("id", "")
            pushed += 1

    return pushed


def sync_calendar(
    session: Dict[str, Any],
    emails: List[EmailDeadlineInput],
) -> Tuple[List[CalendarEventItem], int, int]:
    pushed = push_email_deadlines(session, emails)
    events = list_events(session, days=90)
    session["last_synced_at"] = datetime.utcnow().isoformat() + "Z"
    maybe_persist_session(session)
    return events, pushed, len(events)


def create_event(
    session: Dict[str, Any],
    title: str,
    description: str,
    start: str,
    end: str,
    all_day: bool,
) -> CalendarEventItem:
    service = _calendar_client(session)
    if all_day:
        start_day = start[:10]
        start_date = date.fromisoformat(start_day)
        end_day = (end or start)[:10]
        if end_day <= start_day:
            end_day = (start_date + timedelta(days=1)).isoformat()
        body = {
            "summary": title,
            "description": description,
            "start": {"date": start_day},
            "end": {"date": end_day},
        }
    else:
        body = {
            "summary": title,
            "description": description,
            "start": {"dateTime": start, "timeZone": "Asia/Ho_Chi_Minh"},
            "end": {"dateTime": end or start, "timeZone": "Asia/Ho_Chi_Minh"},
        }

    created = service.events().insert(calendarId="primary", body=body).execute()
    return _google_event_to_item(created)


def update_event(
    session: Dict[str, Any],
    event_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    all_day: Optional[bool] = None,
) -> CalendarEventItem:
    service = _calendar_client(session)
    existing = service.events().get(calendarId="primary", eventId=event_id).execute()

    if title is not None:
        existing["summary"] = title
    if description is not None:
        existing["description"] = description
    if start is not None:
        is_all_day = all_day if all_day is not None else "date" in existing.get("start", {})
        if is_all_day:
            existing["start"] = {"date": start[:10]}
            end_day = (end or start)[:10]
            existing["end"] = {"date": end_day}
        else:
            existing["start"] = {"dateTime": start, "timeZone": "Asia/Ho_Chi_Minh"}
            existing["end"] = {"dateTime": end or start, "timeZone": "Asia/Ho_Chi_Minh"}

    updated = service.events().update(calendarId="primary", eventId=event_id, body=existing).execute()
    return _google_event_to_item(updated)


def delete_event(session: Dict[str, Any], event_id: str) -> None:
    service = _calendar_client(session)
    service.events().delete(calendarId="primary", eventId=event_id).execute()
    synced = session.get("synced_deadline_keys", {})
    for key, value in list(synced.items()):
        if value == event_id:
            synced.pop(key, None)
    maybe_persist_session(session)


def disconnect_calendar(session: Dict[str, Any]) -> None:
    session.pop("google_oauth", None)
    session.pop("synced_deadline_keys", None)
    session.pop("last_synced_at", None)
    maybe_persist_session(session)
