from fastapi import APIRouter, HTTPException

from src.schemas.email import FetchEmailsRequest, FetchEmailsResponse
from src.services.email_service import fetch_emails

router = APIRouter(tags=["emails"])


@router.post("/emails/fetch", response_model=FetchEmailsResponse)
def fetch_user_emails(payload: FetchEmailsRequest) -> FetchEmailsResponse:
    try:
        emails = fetch_emails(payload.email, payload.app_password, payload.limit)
        return FetchEmailsResponse(emails=emails)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
