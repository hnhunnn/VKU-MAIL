from typing import Any, Dict

from src.repositories import session_repository


def persist_session(session_token: str, session: Dict[str, Any]) -> None:
    session_repository.save_session(session_token, session)


def maybe_persist_session(session: Dict[str, Any]) -> None:
    token = session.get("session_token")
    if token:
        persist_session(token, session)
