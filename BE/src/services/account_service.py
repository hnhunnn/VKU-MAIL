"""
account_service.py
==================
GHI CHÚ TỔNG QUAN:
    Module này quản lý toàn bộ vòng đời tài khoản người dùng:
    - Đăng nhập bằng Gmail App Password (IMAP) hoặc Google OAuth.
    - Duy trì phiên đăng nhập (session token) bảo mật.
    - Đính kèm thông tin OAuth Google Calendar vào phiên đã có.
    - Đọc/ghi hồ sơ sinh viên (profile) theo email.
"""

import secrets
from typing import Any, Dict, Optional, Tuple

from src.repositories import profile_repository
from src.repositories import session_repository
from src.services.email_service import verify_login
from src.services.chat_service import clear_chat_history
from src.services.profile_service import normalize_profile
from src.services.session_store import persist_session


def _normalize_app_password(app_password: str) -> str:
    # GHI CHÚ: Xóa tất cả khoảng trắng trong App Password của Google
    # (Google hiển thị App Password dạng "xxxx xxxx xxxx xxxx" – cần gỡ bỏ space trước khi dùng)
    return app_password.replace(" ", "").strip()


def _new_session(email: str, app_password: str) -> Dict[str, Any]:
    # GHI CHÚ: Tạo cấu trúc dict mặc định cho một phiên đăng nhập mới
    # Bao gồm email, mật khẩu app, phương thức xác thực, thông tin oauth calendar,
    # cache hộp thư đến và danh sách deadline đã đồng bộ tránh trùng lặp
    return {
        "email": email,
        "gmail_app_password": app_password,
        "auth_method": "app_password",
        "google_oauth": None,           # Sẽ được điền khi kết nối Google Calendar
        "oauth_code_verifier": "",      # PKCE code verifier tạm thời cho luồng OAuth
        "synced_deadline_keys": {},     # Tập hợp deadline đã đẩy lên Calendar (tránh đẩy trùng)
        "last_synced_at": None,         # Thời điểm đồng bộ email lần cuối
        "inbox_cache": {"key": "", "by_id": {}},  # Cache nội dung hộp thư đến tăng tốc hiển thị
    }


def login_with_google_oauth(email: str, oauth_data: Dict[str, Any]) -> str:
    # GHI CHÚ: Tạo phiên đăng nhập thông qua Google OAuth (không cần App Password)
    # Sinh session_token ngẫu nhiên 32 bytes an toàn, lưu vào DB session
    session_token = secrets.token_urlsafe(32)
    session = _new_session(email.strip(), "")
    session["auth_method"] = "google_oauth"
    session["google_oauth"] = oauth_data   # Lưu token Google trực tiếp vào phiên
    session_repository.create_session(session_token, session)
    return session_token


def login_with_app_password(email: str, app_password: str) -> Tuple[bool, str, Optional[str]]:
    # GHI CHÚ: Đăng nhập bằng Gmail App Password
    # Bước 1: Chuẩn hóa mật khẩu (xóa khoảng trắng do Google thêm khi hiển thị)
    normalized_password = _normalize_app_password(app_password)
    # Bước 2: Kiểm tra thực tế bằng cách kết nối thử IMAP SSL với Gmail
    ok, message = verify_login(email.strip(), normalized_password)
    if not ok:
        # Trả về lỗi nếu kết nối không thành công (sai email, sai mật khẩu, v.v.)
        return False, message, None

    # Bước 3: Sinh session_token bảo mật và lưu phiên đăng nhập vào repository
    session_token = secrets.token_urlsafe(32)
    session = _new_session(email.strip(), normalized_password)
    session["auth_method"] = "app_password"
    session_repository.create_session(session_token, session)
    return True, "Login success.", session_token


def logout_account(session_token: str) -> None:
    # GHI CHÚ: Đăng xuất - xóa lịch sử chat AI và xóa phiên làm việc khỏi DB
    clear_chat_history(session_token)       # Xóa ngữ cảnh hội thoại chatbot đã lưu
    session_repository.delete_session(session_token)  # Xóa hoàn toàn session khỏi cơ sở dữ liệu


def get_session_credentials(session_token: str) -> Optional[Dict[str, Any]]:
    # GHI CHÚ: Lấy đầy đủ thông tin phiên làm việc theo session_token
    # Bao gồm: token xác thực, email, mật khẩu app, oauth, và hồ sơ sinh viên từ DB profile
    session = session_repository.get_session(session_token)
    if session is None:
        return None
    session["session_token"] = session_token
    # Nạp thêm profile sinh viên (tên, MSSV, lớp...) từ bảng profile tương ứng
    session["student_profile"] = profile_repository.get_profile_by_email(session.get("email", ""))
    return session


def require_session(session_token: str) -> Dict[str, Any]:
    # GHI CHÚ: Decorator bảo vệ – tất cả API yêu cầu đăng nhập đều dùng hàm này
    # Ném ValueError nếu session không tồn tại hoặc đã hết hạn
    session = get_session_credentials(session_token)
    if session is None:
        raise ValueError("Session expired. Please login again.")
    return session


def attach_google_oauth(session_token: str, oauth_data: Dict[str, Any]) -> None:
    # GHI CHÚ: Đính kèm token OAuth Google Calendar vào phiên đăng nhập bằng App Password đang có
    # Cho phép người dùng đăng nhập App Password rồi kết nối thêm Google Calendar riêng biệt
    session = require_session(session_token)
    session["google_oauth"] = oauth_data
    persist_session(session_token, session)  # Lưu lại session đã cập nhật


def get_student_profile(session_token: str) -> Dict[str, str]:
    # GHI CHÚ: Lấy hồ sơ sinh viên (tên, MSSV, lớp...) từ DB theo email trong phiên làm việc
    session = require_session(session_token)
    return profile_repository.get_profile_by_email(session["email"])


def update_student_profile(session_token: str, profile: Dict[str, Any]) -> Dict[str, str]:
    # GHI CHÚ: Cập nhật hồ sơ sinh viên - chuẩn hóa dữ liệu qua normalize_profile
    # trước khi ghi vào DB để đảm bảo các trường đều là chuỗi sạch
    session = require_session(session_token)
    return profile_repository.save_profile_by_email(session["email"], normalize_profile(profile))
