import asyncio

from fastapi import APIRouter, HTTPException

from src.config.settings import settings
from src.schemas.chat import (
    ChatCalendarDraft,
    ChatCalendarDraftRequest,
    ChatCalendarDraftResponse,
    ChatComposeDraftRequest,
    ChatComposeDraftResponse,
    ChatEmailDraft,
    ChatEmailItem,
    ChatEmailListRequest,
    ChatEmailListResponse,
    ChatRequest,
    ChatResponse,
    ChatSource,
    ChatStatusResponse,
)
from src.services.account_service import get_session_credentials
from src.services.chat_calendar_service import draft_calendar_event
from src.services.chat_compose_service import draft_compose_email
from src.services.chat_service import answer_question, is_llm_configured, list_pickable_emails
from src.services import calendar_service

router = APIRouter(tags=["chat"])


@router.get("/chat/status", response_model=ChatStatusResponse)
def chat_status() -> ChatStatusResponse:
    return ChatStatusResponse(
        configured=is_llm_configured(),
        model=settings.openrouter_model,
    )


@router.post("/chat/emails", response_model=ChatEmailListResponse)
async def chat_email_list(payload: ChatEmailListRequest) -> ChatEmailListResponse:
    session = get_session_credentials(payload.session_token)
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")

    emails = await asyncio.to_thread(
        list_pickable_emails,
        payload.session_token,
        payload.days,
    )
    return ChatEmailListResponse(
        emails=[ChatEmailItem(**item) for item in emails],
        days=payload.days,
    )
 
@router.post("/chat/compose-draft", response_model=ChatComposeDraftResponse)
async def chat_compose_draft(payload: ChatComposeDraftRequest) -> ChatComposeDraftResponse:
    session = get_session_credentials(payload.session_token)
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")

    try:
        previous = None
        if payload.previous_draft is not None:
            previous = {
                "to_email": payload.previous_draft.to_email,
                "to_name": payload.previous_draft.to_name,
                "subject": payload.previous_draft.subject,
                "body": payload.previous_draft.body,
            }
        result = await asyncio.to_thread(
            draft_compose_email,
            session,
            payload.instruction,
            payload.reply_to_imap_id,
            previous,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Compose draft failed.") from exc

    return ChatComposeDraftResponse(
        summary=result["summary"],
        draft=ChatEmailDraft(
            to_email=result["to_email"],
            to_name=result["to_name"],
            subject=result["subject"],
            body=result["body"],
        ),
    )


@router.post("/chat/calendar-draft", response_model=ChatCalendarDraftResponse)
async def chat_calendar_draft(payload: ChatCalendarDraftRequest) -> ChatCalendarDraftResponse:
    # 1. Xác thực session_token từ Frontend để lấy phiên thông tin xác thực
    session = get_session_credentials(payload.session_token)
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")

    try:
        # 2. Định dạng lại bản nháp cũ được Frontend gửi lên (nếu có) để phục vụ việc chỉnh sửa lịch cũ qua Chatbot
        previous = None
        if payload.previous_draft is not None:
            previous = {
                "title": payload.previous_draft.title,
                "description": payload.previous_draft.description,
                "start": payload.previous_draft.start,
                "end": payload.previous_draft.end,
                "all_day": payload.previous_draft.all_day,
            }
        # 3. Thực hiện chạy hàm draft_calendar_event trong một thread phụ để tránh làm nghẽn Event Loop của FastAPI khi gọi API OpenRouter
        result = await asyncio.to_thread(
            draft_calendar_event,
            session,
            payload.instruction,
            payload.focus_imap_id,
            previous,
        )
        # 4. Kiểm tra xem tài khoản sinh viên đã được liên kết với Google Calendar chưa
        connected = bool(calendar_service.get_calendar_status(session).get("connected"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Calendar draft failed.") from exc

    # 5. Trả về cấu trúc bản nháp lịch và cờ trạng thái kết nối lịch cho Frontend
    return ChatCalendarDraftResponse(
        summary=result["summary"],
        draft=ChatCalendarDraft(
            title=result["title"],
            description=result["description"],
            start=result["start"],
            end=result["end"],
            all_day=result["all_day"],
        ),
        calendar_connected=connected,
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(payload: ChatRequest) -> ChatResponse:
    session = get_session_credentials(payload.session_token)
    if session is None:
        raise HTTPException(status_code=401, detail="Session expired. Please login again.")

    try:
        answer, sources, mode, pickable = await asyncio.to_thread(
            answer_question,
            session,
            payload.message,
            payload.focus_imap_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Chat request failed.") from exc

    return ChatResponse(
        answer=answer,
        sources=[ChatSource(**item) for item in sources],
        mode=mode,
        pickable_emails=[ChatEmailItem(**item) for item in pickable],
    )
