import logging

from fastapi import Request
from fastapi.responses import RedirectResponse

from src.services.account_service import attach_google_oauth, login_with_google_oauth, require_session
from src.services.session_store import persist_session
from src.services.google_oauth_service import (
    calendar_scopes,
    exchange_code_for_token,
    fetch_google_user_email,
    live_settings,
    login_error_redirect,
    login_scopes,
    login_success_redirect,
    oauth_error_redirect,
    oauth_redirect_uri,
    parse_calendar_oauth_state,
    parse_login_oauth_state,
    pop_pending_login,
)

logger = logging.getLogger(__name__)


def handle_google_oauth_callback(request: Request, code: str = "", state: str = "") -> RedirectResponse:
    # 1. Đọc địa chỉ Front-end để chuyển hướng người dùng khi kết thúc
    frontend = live_settings().google_frontend_url
    # 2. Lấy URL callback đầy đủ hiện tại để làm tham số xác minh OAuth
    callback_url = str(request.url)
    # 3. Lấy URI redirect đăng ký khớp với Google Cloud Console
    redirect_uri = oauth_redirect_uri()

    # 4. Kiểm tra xem state có thuộc luồng đăng nhập Google Login hay không
    login_nonce = parse_login_oauth_state(state)
    if login_nonce:
        try:
            # Nếu Google không trả về mã xác thực code, chuyển hướng về thông báo lỗi
            if not code:
                return RedirectResponse(login_error_redirect(frontend, "invalid_state"))

            # Lấy thông tin code_verifier đã đăng ký tương ứng với login nonce
            pending = pop_pending_login(login_nonce)
            # Trao đổi mã code nhận được để lấy tokens xác thực của luồng Login
            oauth_data = exchange_code_for_token(
                code,
                callback_url,
                pending.get("code_verifier", ""),
                scopes=login_scopes(),
                redirect_uri=redirect_uri,
            )
            # Gọi API Google lấy email tài khoản vừa đăng nhập
            user_email = fetch_google_user_email(oauth_data)
            # Thực hiện lưu phiên đăng nhập của người dùng vào cơ sở dữ liệu và sinh session_token
            session_token = login_with_google_oauth(user_email, oauth_data)
            # Chuyển hướng người dùng về trang chủ kèm theo session_token báo đăng nhập thành công
            return RedirectResponse(login_success_redirect(frontend, session_token))
        except ValueError as exc:
            logger.warning("Google login callback rejected: %s", exc)
            return RedirectResponse(login_error_redirect(frontend, "oauth_failed", str(exc)))
        except Exception as exc:
            logger.exception("Google login callback failed")
            return RedirectResponse(login_error_redirect(frontend, "oauth_failed", str(exc)))

    # 5. Nếu không phải đăng nhập, thì đây là luồng kết nối Google Calendar
    try:
        # Phân tích state để lấy session_token của phiên làm việc hiện tại
        session_token = parse_calendar_oauth_state(state)
        # Nếu thiếu session_token hoặc Google không trả về code xác thực
        if not session_token or not code:
            return RedirectResponse(oauth_error_redirect(frontend, "invalid_state"))

        # Lấy thông tin phiên làm việc hiện tại từ DB bằng session_token
        session = require_session(session_token)
        # Lấy mã code_verifier PKCE đã lưu trong phiên làm việc
        code_verifier = session.pop("oauth_code_verifier", "") or ""
        # Lưu lại thay đổi của session để xóa code_verifier tạm
        persist_session(session_token, session)
        # Tiến hành đổi mã code lấy token truy cập Google Calendar
        oauth_data = exchange_code_for_token(
            code,
            callback_url,
            code_verifier,
            scopes=calendar_scopes(),
            redirect_uri=redirect_uri,
        )
        # Đính kèm thông tin token Google Calendar vừa lấy được vào phiên làm việc hiện tại
        attach_google_oauth(session_token, oauth_data)
        # Chuyển hướng người dùng về frontend với thông báo lịch đã kết nối thành công
        return RedirectResponse(f"{frontend.rstrip('/')}/?calendar=connected")
    except ValueError as exc:
        logger.warning("OAuth callback rejected: %s", exc)
        return RedirectResponse(oauth_error_redirect(frontend, "oauth_failed", str(exc)))
    except Exception as exc:
        logger.exception("OAuth callback failed")
        return RedirectResponse(oauth_error_redirect(frontend, "oauth_failed", str(exc)))
