import logging
import os
import secrets
from typing import Any, Dict, Optional, Tuple
from urllib.parse import quote

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow

from src.config.settings import Settings

os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")
os.environ.setdefault("OAUTHLIB_INSECURE_TRANSPORT", "1")

OAUTH_STATE_PREFIX = "vku:"
LOGIN_STATE_PREFIX = f"{OAUTH_STATE_PREFIX}login:"
logger = logging.getLogger(__name__)

_PENDING_LOGIN: Dict[str, Dict[str, str]] = {}


def live_settings() -> Settings:
    # Khởi tạo và trả về đối tượng cấu hình Settings để đọc các giá trị môi trường mới nhất từ file .env
    return Settings()


def is_google_oauth_configured() -> bool:
    # Đọc cấu hình settings hiện thời
    current = live_settings()
    # Kiểm tra xem cả Client ID và Client Secret của Google đã được điền trong file .env chưa
    return bool(current.google_client_id and current.google_client_secret)


def calendar_scopes() -> list[str]:
    # Lấy đối tượng cấu hình hiện tại
    current = live_settings()
    # Tách chuỗi scopes Google Calendar bằng dấu phẩy, loại bỏ khoảng trắng thừa ở mỗi scope và lọc bỏ phần tử rỗng
    return [scope.strip() for scope in current.google_calendar_scopes.split(",") if scope.strip()]


def login_scopes() -> list[str]:
    # Lấy đối tượng cấu hình hiện tại
    current = live_settings()
    # Tách chuỗi scopes đăng nhập bằng dấu phẩy, loại bỏ khoảng trắng và lọc các scope hợp lệ
    return [scope.strip() for scope in current.google_login_scopes.split(",") if scope.strip()]


def _client_config() -> Dict[str, Any]:
    # Lấy đối tượng cấu hình hiện tại để nạp các thông tin kết nối ứng dụng
    current = live_settings()
    # Tập hợp các redirect URI cho phép từ Google Console gồm link callback calendar và link callback login
    redirect_uris = {
        current.google_redirect_uri,
        current.google_login_redirect_uri,
    }
    # Trả về cấu hình định dạng JSON/Dictionary mà thư viện Google OAuth Flow yêu cầu
    return {
        "web": {
            "client_id": current.google_client_id, # Client ID của ứng dụng đăng ký trên Google Cloud Console
            "client_secret": current.google_client_secret, # Client Secret bảo mật của ứng dụng
            "auth_uri": "https://accounts.google.com/o/oauth2/auth", # Điểm kết nối yêu cầu xác thực người dùng
            "token_uri": "https://oauth2.googleapis.com/token", # Điểm kết nối trao đổi mã code lấy token
            "redirect_uris": [uri for uri in redirect_uris if uri], # Danh sách các URI chuyển hướng hợp lệ
        }
    }


def build_oauth_state(session_token: str) -> str:
    # Tạo chuỗi state bảo mật cho luồng Calendar bằng cách nối tiền tố "vku:" với session_token
    return f"{OAUTH_STATE_PREFIX}{session_token}"


def build_login_oauth_state(nonce: str) -> str:
    # Tạo chuỗi state bảo mật cho luồng Đăng nhập bằng cách nối tiền tố "vku:login:" với chuỗi nonce ngẫu nhiên
    return f"{LOGIN_STATE_PREFIX}{nonce}"


def parse_calendar_oauth_state(state: str) -> Optional[str]:
    # Nếu không có state hoặc state không bắt đầu bằng tiền tố "vku:" thì coi như không hợp lệ
    if not state or not state.startswith(OAUTH_STATE_PREFIX):
        return None
    # Trích xuất phần dữ liệu sau tiền tố "vku:"
    payload = state[len(OAUTH_STATE_PREFIX) :]
    # Nếu payload lại bắt đầu bằng "login:" tức là state của luồng đăng nhập, không phải calendar
    if payload.startswith("login:"):
        return None
    # Trả về session_token trích xuất được hoặc None
    return payload or None


def parse_login_oauth_state(state: str) -> Optional[str]:
    # Nếu không có state hoặc state không bắt đầu bằng tiền tố của luồng đăng nhập "vku:login:"
    if not state or not state.startswith(LOGIN_STATE_PREFIX):
        return None
    # Trích xuất chuỗi nonce ngẫu nhiên sau tiền tố "vku:login:"
    return state[len(LOGIN_STATE_PREFIX) :] or None


def register_pending_login(nonce: str, code_verifier: str) -> None:
    # Lưu code_verifier của cơ chế PKCE vào từ điển pending ứng với key là nonce để xác thực lại ở callback
    _PENDING_LOGIN[nonce] = {"code_verifier": code_verifier}


def pop_pending_login(nonce: str) -> Dict[str, str]:
    # Lấy ra và xóa thông tin code_verifier đã lưu trong bộ nhớ tạm theo nonce để tránh tái sử dụng
    return _PENDING_LOGIN.pop(nonce, {})


def create_authorization_url(session_token: str) -> Tuple[str, Optional[str]]:
    # Đọc cấu hình settings hiện hành
    current = live_settings()
    # Khởi tạo đối tượng Flow từ cấu hình client và định nghĩa các quyền scopes cho Calendar
    flow = Flow.from_client_config(
        _client_config(),
        scopes=calendar_scopes(),
        redirect_uri=current.google_redirect_uri,
    )
    # Tạo URL đăng nhập chuyển hướng cấp quyền Google Calendar
    # access_type="offline" để Google cấp kèm Refresh Token sử dụng lâu dài
    # prompt="consent" để luôn hiển thị màn hình hỏi ý kiến người dùng
    # state để gửi kèm session_token phục vụ xác minh bảo mật khi quay về callback
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=build_oauth_state(session_token),
    )
    # Trả về URL đăng nhập Google Calendar và mã code_verifier sinh tự động của PKCE bảo mật
    return auth_url, getattr(flow, "code_verifier", None)


def oauth_redirect_uri() -> str:
    """Single redirect URI shared by login + calendar (must match Google Console)."""
    current = live_settings()
    return current.google_redirect_uri


def create_login_authorization_url(nonce: str) -> Tuple[str, Optional[str]]:
    # Lấy đối tượng settings hiện thời
    current = live_settings()
    # Tạo đối tượng Flow với các scopes quyền đăng nhập cơ bản (email, profile, email...)
    flow = Flow.from_client_config(
        _client_config(),
        scopes=login_scopes(),
        redirect_uri=oauth_redirect_uri(),
    )
    # Tạo URL xác thực cho luồng đăng nhập, gửi kèm state chứa login nonce bảo mật chống CSRF
    auth_url, _ = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
        state=build_login_oauth_state(nonce),
    )
    # Trả về URL đăng nhập Google và mã xác thực code_verifier của PKCE tương ứng
    return auth_url, getattr(flow, "code_verifier", None) or ""


def exchange_code_for_token(
    code: str,
    authorization_response: str = "",
    code_verifier: str = "",
    *,
    scopes: Optional[list[str]] = None,
    redirect_uri: Optional[str] = None,
) -> Dict[str, Any]:
    # Lấy đối tượng settings hiện thời
    current = live_settings()
    # Xác định danh sách scopes sử dụng (mặc định là scopes Google Calendar)
    use_scopes = scopes or calendar_scopes()
    # Xác định đường dẫn redirect callback sử dụng
    use_redirect = redirect_uri or current.google_redirect_uri
    # Tạo lại đối tượng Flow để phục vụ việc gửi yêu cầu trao đổi mã token
    flow = Flow.from_client_config(
        _client_config(),
        scopes=use_scopes,
        redirect_uri=use_redirect,
    )
    # Gắn mã code_verifier PKCE nếu được truyền vào để khớp thông tin bảo mật lúc tạo URL
    if code_verifier:
        flow.code_verifier = code_verifier
    try:
        # Nếu có URL callback đầy đủ thì dùng nó để fetch_token, ngược lại dùng mã code trực tiếp
        if authorization_response:
            flow.fetch_token(authorization_response=authorization_response)
        else:
            flow.fetch_token(code=code)
    except Exception as exc:
        # Ghi nhận log khi trao đổi mã code thất bại
        logger.exception("Google OAuth token exchange failed")
        raise ValueError(f"OAuth token exchange failed: {exc}") from exc

    # Lấy credentials (chứa access token, refresh token...) sinh ra từ luồng xác thực Flow
    credentials = flow.credentials
    if not credentials or not credentials.token:
        raise ValueError("OAuth token exchange returned empty credentials.")
    # Định dạng đối tượng Credentials này thành dạng từ điển Python (dict) để sẵn sàng lưu vào session database
    return credentials_to_store(credentials, use_scopes)


def fetch_google_user_email(oauth_data: Dict[str, Any]) -> str:
    # Làm mới credentials nếu hết hạn trước khi gọi API Google
    credentials, _ = refresh_credentials_if_needed(oauth_data)
    # Gọi endpoint lấy thông tin user từ Google, truyền kèm Access Token trong Header Authorization Bearer
    response = requests.get(
        "https://www.googleapis.com/oauth2/v2/userinfo",
        headers={"Authorization": f"Bearer {credentials.token}"},
        timeout=15,
    )
    # Ném lỗi nếu mã trạng thái phản hồi HTTP không phải 200 OK
    response.raise_for_status()
    # Trích xuất trường email từ JSON kết quả trả về của Google
    email = response.json().get("email")
    if not email:
        raise ValueError("Google account has no email address.")
    # Trả về địa chỉ email của người dùng Google dạng chuỗi
    return str(email)


def oauth_error_redirect(frontend: str, reason: str, detail: str = "") -> str:
    # Sinh liên kết redirect về trang frontend khi gặp lỗi trong luồng kết nối Google Calendar, kèm theo tham số truy vấn mã hóa
    base = f"{frontend.rstrip('/')}/?calendar=error&reason={quote(reason)}"
    if detail:
        return f"{base}&detail={quote(detail)}"
    return base


def login_error_redirect(frontend: str, reason: str, detail: str = "") -> str:
    # Sinh liên kết redirect về trang frontend khi gặp lỗi trong luồng đăng nhập Google, kèm tham số mô tả lỗi đã được mã hóa
    base = f"{frontend.rstrip('/')}/?login=error&reason={quote(reason)}"
    if detail:
        return f"{base}&detail={quote(detail)}"
    return base


def login_success_redirect(frontend: str, session_token: str) -> str:
    # Sinh liên kết redirect về trang frontend khi đăng nhập thành công qua Google, chuyển kèm session_token xác thực đăng nhập
    return f"{frontend.rstrip('/')}/?login=success&session_token={quote(session_token)}"


def credentials_to_store(credentials: Credentials, scopes: Optional[list[str]] = None) -> Dict[str, Any]:
    # Ánh xạ các trường thông tin của đối tượng Credentials từ Google sang một Dictionary để lưu xuống cơ sở dữ liệu
    return {
        "token": credentials.token, # Access Token dùng để gọi API (có thời hạn ngắn)
        "refresh_token": credentials.refresh_token, # Refresh Token dùng để làm mới Access Token (thời hạn dài)
        "token_uri": credentials.token_uri, # URL endpoint dùng để làm mới token của Google
        "client_id": credentials.client_id, # Client ID của ứng dụng
        "client_secret": credentials.client_secret, # Client Secret bảo mật
        "scopes": list(credentials.scopes or scopes or calendar_scopes()), # Danh sách các scopes quyền được cấp
        "expiry": credentials.expiry.isoformat() if credentials.expiry else None, # Thời điểm hết hạn của Access token định dạng chuỗi ISO
    }


def store_to_credentials(data: Dict[str, Any]) -> Credentials:
    expiry = None
    # Nếu trong dict có cấu hình thời gian hết hạn thì phân tích chuỗi ISO ngược lại thành đối tượng datetime
    if data.get("expiry"):
        from datetime import datetime

        expiry = datetime.fromisoformat(data["expiry"])
    # Khởi tạo và trả về đối tượng Credentials của Google từ dữ liệu dict
    return Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes"),
        expiry=expiry,
    )


def refresh_credentials_if_needed(oauth_data: Dict[str, Any]) -> Tuple[Credentials, bool]:
    # Khôi phục đối tượng Credentials từ cấu hình lưu trong session
    credentials = store_to_credentials(oauth_data)
    refreshed = False
    # Nếu token đã hết hạn và có Refresh Token đi kèm
    if credentials.expired and credentials.refresh_token:
        # Gọi API Google để yêu cầu cấp lại Access Token mới bằng Request của google-auth
        credentials.refresh(Request())
        # Đánh dấu cờ refreshed thành True để hệ thống biết cần cập nhật lại session lưu trữ mới
        refreshed = True
    return credentials, refreshed


def new_login_nonce() -> str:
    # Sinh một chuỗi ngẫu nhiên dài 16 bytes được mã hóa URL-safe để làm nonce bảo mật cho luồng đăng nhập Google
    return secrets.token_urlsafe(16)
