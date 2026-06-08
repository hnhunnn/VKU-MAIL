from fastapi import APIRouter, HTTPException

from src.schemas.email import FetchEmailsRequest, FetchEmailsResponse
from src.services.account_service import get_session_credentials
from src.services.email_service import fetch_emails

router = APIRouter(tags=["emails"])


@router.post("/emails/fetch", response_model=FetchEmailsResponse)
def fetch_user_emails(payload: FetchEmailsRequest) -> FetchEmailsResponse:
    try:
        creds = get_session_credentials(payload.session_token)
        if creds is None:
            raise HTTPException(status_code=401, detail="Session expired. Please login again.")
        emails = fetch_emails(
            creds["email"],
            creds["gmail_app_password"],
            limit=payload.limit,
            days=payload.days,
        )
        return FetchEmailsResponse(emails=emails)
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
