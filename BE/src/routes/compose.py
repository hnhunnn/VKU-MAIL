from fastapi import APIRouter, HTTPException

from src.schemas.compose import (
    ComposePreviewRequest,
    ComposePreviewResponse,
    SendEmailRequest,
    SendEmailResponse,
)
from src.services.account_service import get_session_credentials
from src.services.email_service import send_email
from src.services.template_service import render_template

router = APIRouter(tags=["compose"])


@router.post("/compose/preview", response_model=ComposePreviewResponse)
def preview_email(payload: ComposePreviewRequest) -> ComposePreviewResponse:
    try:
        rendered = render_template(
            payload.template_key,
            {
                "lecturer_name": payload.lecturer_name,
                "student_name": payload.student_name,
                "student_id": payload.student_id,
                "home_class": payload.home_class,
                "class_module": payload.class_module,
                "course_name": payload.course_name,
                "reason": payload.reason,
            },
        )
        return ComposePreviewResponse(
            to=payload.lecturer_email,
            subject=rendered["subject"],
            body=rendered["body"],
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/compose/send", response_model=SendEmailResponse)
def send_compose_email(payload: SendEmailRequest) -> SendEmailResponse:
    creds = get_session_credentials(payload.session_token)
    if creds is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")
    ok, message = send_email(
        username=creds["email"],
        password=creds.get("gmail_app_password", ""),
        to_email=payload.to_email,
        subject=payload.subject,
        body=payload.body,
        attachment_name=payload.attachment_name,
        attachment_base64=payload.attachment_base64,
        session=creds,
    )
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    return SendEmailResponse(success=True, message=message)
