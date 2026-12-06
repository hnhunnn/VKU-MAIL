import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from src.schemas.calendar import (
    CalendarStatusResponse,
    CreateEventRequest,
    DeleteEventRequest,
    ListEventsRequest,
    ListEventsResponse,
    MutationResponse,
    OAuthStartRequest,
    OAuthStartResponse,
    SessionRequest,
    SyncCalendarRequest,
    SyncCalendarResponse,
    UpdateEventRequest,
)
from src.services import calendar_service
from src.services.account_service import get_session_credentials, require_session
from src.services.session_store import persist_session
from src.services.google_oauth_service import (
    create_authorization_url,
    is_google_oauth_configured,
)
from src.services.oauth_callback_handler import handle_google_oauth_callback

router = APIRouter(prefix="/calendar", tags=["calendar"])
logger = logging.getLogger(__name__)


@router.get("/config")
def calendar_config() -> dict:
    # Trả về thông tin cấu hình xem ứng dụng đã điền Google Client Credentials chưa
    return {"configured": is_google_oauth_configured()}


def _configured_or_503() -> None:
    if not is_google_oauth_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "Google Calendar OAuth is not configured. "
                "Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in BE/.env"
            ),
        )


@router.post("/oauth/start", response_model=OAuthStartResponse)
def start_oauth(payload: OAuthStartRequest) -> OAuthStartResponse:
    # 1. Yêu cầu cấu hình Client ID và Secret của Google trong .env
    _configured_or_503()
    try:
        # 2. Xác thực session_token nhận được từ Frontend
        session = require_session(payload.session_token)
        # 3. Nếu tài khoản đã được kết nối Google Calendar từ trước, báo lỗi
        if session.get("google_oauth"):
            raise HTTPException(status_code=400, detail="Google Calendar is already connected.")
        # 4. Sinh URL cấp quyền và code_verifier bảo mật PKCE
        auth_url, code_verifier = create_authorization_url(payload.session_token)
        # 5. Lưu tạm code_verifier vào session để đối chứng ở bước callback
        if code_verifier:
            session["oauth_code_verifier"] = code_verifier
            persist_session(payload.session_token, session)
        # 6. Trả URL cấp quyền về cho Frontend điều hướng người dùng
        return OAuthStartResponse(auth_url=auth_url)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/oauth/callback")
def oauth_callback(request: Request, code: str = "", state: str = "") -> RedirectResponse:
    # Chuyển tiếp request, mã code xác thực và state đến hàm xử lý callback chung
    _configured_or_503()
    return handle_google_oauth_callback(request, code, state)


@router.post("/status", response_model=CalendarStatusResponse)
def calendar_status(payload: SessionRequest) -> CalendarStatusResponse:
    try:
        # 1. Xác thực session_token từ Frontend để lấy phiên người dùng
        session = require_session(payload.session_token)
        # 2. Truy vấn trạng thái lịch hiện thời của phiên làm việc
        status = calendar_service.get_calendar_status(session)
        # 3. Trả về cấu trúc trạng thái chi tiết
        return CalendarStatusResponse(
            connected=status["connected"],
            email=status.get("email"),
            last_synced_at=status.get("last_synced_at"),
            configured=is_google_oauth_configured(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/disconnect")
def disconnect_calendar(payload: SessionRequest) -> dict:
    try:
        # 1. Xác thực session_token để lấy phiên người dùng
        session = require_session(payload.session_token)
        # 2. Xóa các cấu hình Google OAuth trong session để ngắt kết nối
        calendar_service.disconnect_calendar(session)
        return {"ok": True}
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@router.post("/events/list", response_model=ListEventsResponse)
def list_calendar_events(payload: ListEventsRequest) -> ListEventsResponse:
    _configured_or_503()
    try:
        # 1. Lấy thông tin phiên làm việc hiện hành của user
        session = require_session(payload.session_token)
        # 2. Truy xuất danh sách các sự kiện lịch cá nhân của user
        events = calendar_service.list_events(session, days=payload.days)
        # 3. Trả danh sách sự kiện về cho frontend
        return ListEventsResponse(events=events)
    except ValueError as exc:
        status = 401 if "Session expired" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/sync", response_model=SyncCalendarResponse)
def sync_calendar(payload: SyncCalendarRequest) -> SyncCalendarResponse:
    _configured_or_503()
    try:
        # 1. Lấy thông tin phiên làm việc hiện hành của user
        session = require_session(payload.session_token)
        # 2. Thực hiện đồng bộ các deadline từ email lên lịch
        events, pushed, pulled = calendar_service.sync_calendar(session, payload.emails)
        # 3. Trả về kết quả đồng bộ thành công
        return SyncCalendarResponse(
            events=events,
            pushed_count=pushed,
            pulled_count=pulled,
            last_synced_at=session.get("last_synced_at"),
        )
    except ValueError as exc:
        status = 401 if "Session expired" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/events/create", response_model=MutationResponse)
def create_calendar_event(payload: CreateEventRequest) -> MutationResponse:
    _configured_or_503()
    try:
        # 1. Lấy thông tin phiên làm việc hiện hành của user
        session = require_session(payload.session_token)
        # 2. Gọi service để ghi sự kiện mới lên Google Calendar
        event = calendar_service.create_event(
            session,
            title=payload.title,
            description=payload.description,
            start=payload.start,
            end=payload.end,
            all_day=payload.all_day,
        )
        return MutationResponse(event=event)
    except ValueError as exc:
        status = 401 if "Session expired" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/events/update", response_model=MutationResponse)
def update_calendar_event(payload: UpdateEventRequest) -> MutationResponse:
    _configured_or_503()
    try:
        # 1. Lấy thông tin phiên làm việc hiện hành của user
        session = require_session(payload.session_token)
        # 2. Gọi service để cập nhật sự kiện cũ trên Google Calendar
        event = calendar_service.update_event(
            session,
            event_id=payload.event_id,
            title=payload.title,
            description=payload.description,
            start=payload.start,
            end=payload.end,
            all_day=payload.all_day,
        )
        return MutationResponse(event=event)
    except ValueError as exc:
        status = 401 if "Session expired" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/events/delete", response_model=MutationResponse)
def delete_calendar_event(payload: DeleteEventRequest) -> MutationResponse:
    _configured_or_503()
    try:
        # 1. Lấy thông tin phiên làm việc hiện hành của user
        session = require_session(payload.session_token)
        # 2. Gọi service thực hiện xóa sự kiện
        calendar_service.delete_event(session, payload.event_id)
        return MutationResponse()
    except ValueError as exc:
        status = 401 if "Session expired" in str(exc) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
