from typing import Any, Dict, List, Optional

from sqlalchemy import delete, select

from src.db.base import SessionLocal
from src.db.models import EmailMetadata, UserSession
from src.utils.crypto import decrypt_json, decrypt_text, encrypt_json, encrypt_text


def _inbox_cache_from_rows(row: UserSession) -> Dict[str, Any]:
    by_id = {email.imap_id: email.to_dict() for email in row.emails}
    return {
        "key": row.inbox_cache_key or "",
        "by_id": by_id,
    }


def _session_to_dict(row: UserSession) -> Dict[str, Any]:
    oauth_code_verifier = ""
    if row.encrypted_oauth_code_verifier:
        oauth_code_verifier = decrypt_text(row.encrypted_oauth_code_verifier)

    return {
        "session_token": row.session_token,
        "email": row.email,
        "auth_method": row.auth_method,
        "gmail_app_password": decrypt_text(row.encrypted_app_password or ""),
        "google_oauth": decrypt_json(row.encrypted_google_oauth or ""),
        "oauth_code_verifier": oauth_code_verifier,
        "synced_deadline_keys": dict(row.synced_deadline_keys or {}),
        "last_synced_at": row.last_synced_at,
        "inbox_cache": _inbox_cache_from_rows(row),
    }


def _apply_session_dict(row: UserSession, data: Dict[str, Any]) -> None:
    row.email = data.get("email", row.email)
    row.auth_method = data.get("auth_method", row.auth_method or "app_password")

    app_password = data.get("gmail_app_password", "")
    row.encrypted_app_password = encrypt_text(app_password) if app_password else None

    oauth = data.get("google_oauth")
    row.encrypted_google_oauth = encrypt_json(oauth) if oauth else None

    code_verifier = data.get("oauth_code_verifier", "")
    row.encrypted_oauth_code_verifier = encrypt_text(code_verifier) if code_verifier else None

    row.synced_deadline_keys = dict(data.get("synced_deadline_keys") or {})
    row.last_synced_at = data.get("last_synced_at")

    inbox_cache = data.get("inbox_cache") or {}
    row.inbox_cache_key = inbox_cache.get("key") or row.inbox_cache_key


def _upsert_email_metadata(db, row: UserSession, by_id: Dict[str, Dict[str, Any]]) -> None:
    if not by_id:
        return

    existing = {email.imap_id: email for email in row.emails}
    for imap_id, payload in by_id.items():
        record = existing.get(imap_id)
        if record is None:
            record = EmailMetadata(session_id=row.id, imap_id=imap_id)
            row.emails.append(record)
            db.add(record)

        record.subject = payload.get("subject", "")
        record.received_at = payload.get("time", "")
        record.label = payload.get("label", "Info")
        record.confidence = float(payload.get("confidence", 0.0))
        record.deadlines = list(payload.get("deadline") or [])
        record.money = list(payload.get("money") or [])
        record.gmail_link = payload.get("gmail_link", "")
        record.sender_name = payload.get("sender_name", "")
        record.sender_email = payload.get("sender_email", "")


def create_session(session_token: str, data: Dict[str, Any]) -> None:
    with SessionLocal() as db:
        row = UserSession(session_token=session_token)
        _apply_session_dict(row, data)
        db.add(row)
        db.flush()
        inbox_cache = data.get("inbox_cache") or {}
        _upsert_email_metadata(db, row, inbox_cache.get("by_id", {}))
        db.commit()


def get_session(session_token: str) -> Optional[Dict[str, Any]]:
    with SessionLocal() as db:
        row = db.scalar(
            select(UserSession).where(UserSession.session_token == session_token)
        )
        if row is None:
            return None
        return _session_to_dict(row)


def save_session(session_token: str, data: Dict[str, Any]) -> None:
    with SessionLocal() as db:
        row = db.scalar(
            select(UserSession).where(UserSession.session_token == session_token)
        )
        if row is None:
            return
        _apply_session_dict(row, data)
        inbox_cache = data.get("inbox_cache") or {}
        cache_key = inbox_cache.get("key", "")
        if cache_key and cache_key != row.inbox_cache_key:
            db.execute(delete(EmailMetadata).where(EmailMetadata.session_id == row.id))
            row.emails.clear()
            row.inbox_cache_key = cache_key
        _upsert_email_metadata(db, row, inbox_cache.get("by_id", {}))
        db.commit()


def delete_session(session_token: str) -> None:
    with SessionLocal() as db:
        row = db.scalar(
            select(UserSession).where(UserSession.session_token == session_token)
        )
        if row is None:
            return
        db.delete(row)
        db.commit()


def list_cached_emails(session_token: str) -> List[Dict[str, Any]]:
    session = get_session(session_token)
    if session is None:
        return []
    return list((session.get("inbox_cache") or {}).get("by_id", {}).values())
