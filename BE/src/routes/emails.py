import asyncio

from fastapi import APIRouter, HTTPException

from src.schemas.email import (
    FetchEmailBodyRequest,
    FetchEmailBodyResponse,
    FetchEmailsRequest,
    FetchEmailsResponse,
)
from src.services.account_service import get_session_credentials
from src.services.email_service import fetch_email_body, fetch_emails

router = APIRouter(tags=["emails"])


@router.post("/emails/fetch", response_model=FetchEmailsResponse)
async def fetch_user_emails(payload: FetchEmailsRequest) -> FetchEmailsResponse:
    try:
        creds = get_session_credentials(payload.session_token)
        if creds is None:
            raise HTTPException(status_code=401, detail="Session expired. Please login again.")
        emails = await asyncio.to_thread(
            fetch_emails,
            creds["email"],
            creds.get("gmail_app_password", ""),
            payload.limit,
            payload.days,
            creds,
        )
        return FetchEmailsResponse(emails=emails)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/emails/body", response_model=FetchEmailBodyResponse)
async def fetch_user_email_body(payload: FetchEmailBodyRequest) -> FetchEmailBodyResponse:
    try:
        creds = get_session_credentials(payload.session_token)
        if creds is None:
            raise HTTPException(status_code=401, detail="Session expired. Please login again.")
        body = await asyncio.to_thread(
            fetch_email_body,
            creds["email"],
            creds.get("gmail_app_password", ""),
            payload.imap_id,
            creds,
        )
        return FetchEmailBodyResponse(imap_id=payload.imap_id, body=body)
    except HTTPException:
        raise
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
