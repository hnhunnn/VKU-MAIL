"""
session_store.py
================
GHI CHÚ TỔNG QUAN:
    Module tiện ích mỏng (thin wrapper) cung cấp hai hàm để lưu phiên làm việc
    vào session_repository (cơ sở dữ liệu phiên – SQLite hoặc Neon PostgreSQL).

    Lý do tách thành module riêng:
    - Tránh import vòng (circular import): các service khác nhau cùng cần lưu session
      nhưng không muốn import trực tiếp từ repository → dùng session_store làm trung gian.
    - Đơn giản hóa việc mock trong unit test: chỉ cần mock persist_session.

    Hai hàm:
    - persist_session()      : Lưu bắt buộc (biết chắc có token).
    - maybe_persist_session(): Lưu tùy điều kiện (kiểm tra token tồn tại trong session dict).
"""

from typing import Any, Dict

from src.repositories import session_repository


def persist_session(session_token: str, session: Dict[str, Any]) -> None:
    """
    GHI CHÚ: Lưu (ghi đè) toàn bộ dữ liệu phiên làm việc vào repository.

    Dùng khi:
    - Gắn thêm google_oauth vào phiên (attach_google_oauth)
    - Xóa code_verifier PKCE sau khi dùng xong (oauth_callback_handler)
    - Cập nhật cache hộp thư (email_service)

    Tham số:
        session_token : Token định danh phiên làm việc (chuỗi 32 bytes URL-safe)
        session       : Dict chứa toàn bộ trạng thái phiên làm việc cần lưu
    """
    session_repository.save_session(session_token, session)


def maybe_persist_session(session: Dict[str, Any]) -> None:
    """
    GHI CHÚ: Lưu phiên làm việc chỉ khi session dict có chứa trường "session_token".

    Dùng trong các hàm service nhận session dict trực tiếp (không có token riêng)
    và muốn tự động lưu khi có thay đổi mà không cần caller truyền token thêm.

    Ví dụ: email_service cập nhật synced_deadline_keys rồi gọi maybe_persist_session(session)
    để lưu lại mà không cần biết token là gì.
    """
    token = session.get("session_token")  # Lấy token nếu có trong session dict
    if token:
        # GHI CHÚ: Chỉ lưu khi tìm thấy token hợp lệ, bỏ qua nếu không có
        persist_session(token, session)
