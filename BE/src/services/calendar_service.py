from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from googleapiclient.discovery import build

from src.schemas.calendar import CalendarEventItem, EmailDeadlineInput
from src.services.session_store import maybe_persist_session
from src.services.google_oauth_service import refresh_credentials_if_needed, store_to_credentials
from src.utils.date_utils import deadline_sync_key, default_event_window, parse_deadline_to_date, to_rfc3339

VKU_SOURCE_KEY = "vku_source"
VKU_DEADLINE_KEY = "vku_deadline_key"


def _require_oauth(session: Dict[str, Any]) -> Dict[str, Any]:
    # Lấy thông tin xác thực Google OAuth từ đối tượng session của user
    oauth = session.get("google_oauth")
    # Nếu chưa từng kết nối (oauth là None hoặc rỗng) thì ném ra lỗi yêu cầu kết nối
    if not oauth:
        raise ValueError("Google Calendar is not connected. Please connect first.")
    # Trả về thông tin xác thực OAuth dạng dict
    return oauth


def _save_refreshed_oauth(session: Dict[str, Any], credentials, refreshed: bool) -> None:
    # Nếu cờ refreshed là True (token đã được tự động làm mới từ Refresh Token)
    if refreshed:
        # Lưu đè thông tin xác thực mới (đã convert từ Credentials sang dict) vào session
        session["google_oauth"] = store_to_credentials(credentials)
        # Ghi nhận cập nhật này xuống cơ sở dữ liệu session lưu trữ
        maybe_persist_session(session)


def _calendar_client(session: Dict[str, Any]):
    # 1. Yêu cầu phải có thông tin Google OAuth trong session người dùng
    oauth = _require_oauth(session)
    # 2. Thực hiện làm mới Access Token tự động nếu token cũ đã hết hạn
    credentials, refreshed = refresh_credentials_if_needed(oauth)
    # 3. Lưu lại token mới vào session/database nếu có quá trình làm mới xảy ra
    _save_refreshed_oauth(session, credentials, refreshed)
    # 4. Khởi dựng và trả về đối tượng client Google Calendar API v3
    return build("calendar", "v3", credentials=credentials, cache_discovery=False)


def _format_google_datetime(value: Dict[str, Any]) -> Tuple[str, str, bool]:
    # Nếu sự kiện có giờ cụ thể (khóa 'dateTime' tồn tại trong dict)
    if "dateTime" in value:
        # Trả về chuỗi thời gian đầy đủ và đánh dấu không phải sự kiện cả ngày (all_day=False)
        return value["dateTime"], value.get("dateTime", ""), False
    # Ngược lại, nếu sự kiện là cả ngày (All-day) thì chỉ có khóa 'date'
    day = value.get("date", "")
    # Trả về ngày định dạng YYYY-MM-DD và đánh dấu sự kiện cả ngày (all_day=True)
    return day, day, True


def _google_event_to_item(event: Dict[str, Any]) -> CalendarEventItem:
    # Trích xuất dữ liệu thời gian bắt đầu và kết thúc từ Google Event
    start_raw = event.get("start", {})
    end_raw = event.get("end", {})
    # Chuẩn hóa định dạng thời gian bắt đầu sang chuỗi và lấy trạng thái all_day
    start, _, all_day_start = _format_google_datetime(start_raw)
    # Chuẩn hóa định dạng thời gian kết thúc sang chuỗi và lấy trạng thái all_day
    end, _, all_day_end = _format_google_datetime(end_raw)
    # Lấy các thuộc tính mở rộng (extendedProperties) được hệ thống tự ghi đè
    props = event.get("extendedProperties", {}).get("private", {})
    # Xác định nguồn gốc sự kiện là đồng bộ từ email học vụ hay tự tạo trên Google Calendar
    source = "email" if props.get(VKU_SOURCE_KEY) == "email" else "google"
    # Ánh xạ thành đối tượng Pydantic CalendarEventItem trả về cho Frontend
    return CalendarEventItem(
        id=event.get("id", ""), # ID định danh duy nhất của sự kiện trên Google
        title=event.get("summary", "(No title)"), # Tiêu đề sự kiện
        description=event.get("description", "") or "", # Nội dung mô tả chi tiết sự kiện
        start=start, # Thời gian bắt đầu
        end=end or start, # Thời gian kết thúc
        all_day=all_day_start or all_day_end, # Cờ đánh dấu sự kiện cả ngày
        source=source, # Nguồn sự kiện
    )


def get_calendar_status(session: Dict[str, Any]) -> Dict[str, Any]:
    # Kiểm tra trạng thái và thông tin kết nối lịch lưu trong session
    return {
        "connected": bool(session.get("google_oauth")), # True nếu đã có cấu hình Google OAuth trong phiên
        "email": session.get("email"), # Địa chỉ email hiện tại
        "last_synced_at": session.get("last_synced_at"), # Thời điểm cuối cùng đồng bộ lịch thành công
    }


def list_events(session: Dict[str, Any], days: int = 90) -> List[CalendarEventItem]:
    # 1. Khởi tạo đối tượng kết nối với API Google Calendar
    service = _calendar_client(session)
    # 2. Xác định mốc thời gian lấy lịch (từ 7 ngày trước đến N ngày trong tương lai)
    start_dt, end_dt = default_event_window(days_past=7, days_future=days)

    # 3. Thực hiện truy vấn danh sách sự kiện từ lịch chính (primary) của sinh viên
    result = (
        service.events()
        .list(
            calendarId="primary", # Lấy trên lịch chính mặc định
            timeMin=to_rfc3339(start_dt), # Giới hạn thời gian tối thiểu dạng RFC3339
            timeMax=to_rfc3339(end_dt), # Giới hạn thời gian tối đa dạng RFC3339
            singleEvents=True, # Tách các sự kiện lặp lại định kỳ thành các sự kiện riêng lẻ
            orderBy="startTime", # Sắp xếp tăng dần theo thời gian bắt đầu
            maxResults=250, # Lấy tối đa 250 sự kiện để tối ưu hóa
        )
        .execute()
    )
    # 4. Ánh xạ từng sự kiện Google Event sang cấu trúc CalendarEventItem của ứng dụng
    return [_google_event_to_item(item) for item in result.get("items", [])]


def _build_all_day_body(title: str, description: str, day: date, sync_key: str) -> Dict[str, Any]:
    # Ngày kết thúc sự kiện cả ngày phải là ngày hôm sau (+1 ngày)
    end_day = day + timedelta(days=1)
    # Trả về cấu trúc Body chuẩn của Google Calendar API cho sự kiện cả ngày
    return {
        "summary": title, # Tiêu đề sự kiện là chủ đề email
        "description": description, # Nội dung chi tiết gồm hạn chót và thông tin người gửi
        "start": {"date": day.isoformat()}, # Ngày bắt đầu YYYY-MM-DD
        "end": {"date": end_day.isoformat()}, # Ngày kết thúc YYYY-MM-DD
        "extendedProperties": {
            # Lưu trữ các thuộc tính ẩn để đánh dấu sự kiện tự động được sinh ra từ VKU Email
            "private": {
                VKU_SOURCE_KEY: "email", # Đánh dấu nguồn gốc từ email
                VKU_DEADLINE_KEY: sync_key, # Lưu mã khóa tránh đồng bộ lặp lại
            }
        },
    }


def push_email_deadlines(
    session: Dict[str, Any],
    emails: List[EmailDeadlineInput],
) -> int:
    # 1. Khởi tạo đối tượng kết nối với API Google Calendar
    service = _calendar_client(session)
    # 2. Khởi tạo hoặc lấy danh sách các khóa đồng bộ lịch đã lưu trong session
    synced = session.setdefault("synced_deadline_keys", {})
    pushed = 0 # Đếm số lượng sự kiện đã đẩy lên thành công

    # 3. Duyệt qua từng email có hạn chót cần đồng bộ
    for mail in emails:
        for deadline_text in [mail.deadline]:
            if not deadline_text:
                continue
            # Tạo chuỗi khóa định danh dựa trên tiêu đề và nội dung deadline của email
            sync_key = deadline_sync_key(mail.subject, deadline_text)
            # Nếu khóa này đã được đẩy lên Google Calendar trước đó thì bỏ qua để tránh trùng lặp
            if sync_key in synced:
                continue

            # Phân tích cú pháp chuỗi deadline để trích xuất ra đối tượng ngày (date)
            event_day = parse_deadline_to_date(deadline_text)
            if not event_day:
                continue

            # Xây dựng nội dung chi tiết mô tả sự kiện lịch
            description_parts = [
                deadline_text,
                f"From: {mail.sender_name or mail.sender_email or 'Unknown'}",
            ]
            if mail.gmail_link:
                description_parts.append(mail.gmail_link)

            # Khởi tạo body cho sự kiện cả ngày
            body = _build_all_day_body(
                title=mail.subject,
                description="\n".join(description_parts),
                day=event_day,
                sync_key=sync_key,
            )
            # Thực hiện chèn sự kiện mới lên Google Calendar của sinh viên
            created = service.events().insert(calendarId="primary", body=body).execute()
            # Ghi nhận ID sự kiện đã tạo ứng với khóa sync_key vào session
            synced[sync_key] = created.get("id", "")
            pushed += 1

    return pushed


def sync_calendar(
    session: Dict[str, Any],
    emails: List[EmailDeadlineInput],
) -> Tuple[List[CalendarEventItem], int, int]:
    # 1. Đẩy tất cả hạn chót từ email chưa được đồng bộ lên Google Calendar
    pushed = push_email_deadlines(session, emails)
    # 2. Tải danh sách sự kiện lịch cá nhân mới nhất từ Google về
    events = list_events(session, days=90)
    # 3. Ghi nhận thời gian đồng bộ thành công mới nhất định dạng ISO UTC
    session["last_synced_at"] = datetime.utcnow().isoformat() + "Z"
    # 4. Lưu lại cập nhật session vào database
    maybe_persist_session(session)
    # 5. Trả về bộ kết quả gồm danh sách sự kiện, số lượng đã đẩy và tổng số lượng sự kiện
    return events, pushed, len(events)


def create_event(
    session: Dict[str, Any],
    title: str,
    description: str,
    start: str,
    end: str,
    all_day: bool,
) -> CalendarEventItem:
    # 1. Khởi tạo đối tượng kết nối với API Google Calendar
    service = _calendar_client(session)
    
    # 2. Nếu là sự kiện cả ngày (all_day=True)
    if all_day:
        # Lấy định dạng ngày YYYY-MM-DD từ chuỗi start
        start_day = start[:10]
        start_date = date.fromisoformat(start_day)
        # Lấy định dạng ngày YYYY-MM-DD từ chuỗi end
        end_day = (end or start)[:10]
        # Quy tắc Google Calendar API yêu cầu ngày kết thúc sự kiện cả ngày phải sau ngày bắt đầu ít nhất 1 ngày
        if end_day <= start_day:
            end_day = (start_date + timedelta(days=1)).isoformat()
        body = {
            "summary": title, # Tiêu đề sự kiện
            "description": description, # Nội dung mô tả sự kiện
            "start": {"date": start_day}, # Định dạng ngày bắt đầu
            "end": {"date": end_day}, # Định dạng ngày kết thúc
        }
    # 3. Nếu là sự kiện có mốc giờ cụ thể (ví dụ cuộc họp, lịch học)
    else:
        body = {
            "summary": title,
            "description": description,
            # Múi giờ mặc định được thiết lập là Asia/Ho_Chi_Minh cho học sinh VKU tại Việt Nam
            "start": {"dateTime": start, "timeZone": "Asia/Ho_Chi_Minh"},
            "end": {"dateTime": end or start, "timeZone": "Asia/Ho_Chi_Minh"},
        }

    # 4. Gửi yêu cầu thêm sự kiện lịch mới lên máy chủ Google Calendar
    created = service.events().insert(calendarId="primary", body=body).execute()
    # 5. Phân tích kết quả trả về của Google để map lại sang định dạng CalendarEventItem
    return _google_event_to_item(created)


def update_event(
    session: Dict[str, Any],
    event_id: str,
    title: Optional[str] = None,
    description: Optional[str] = None,
    start: Optional[str] = None,
    end: Optional[str] = None,
    all_day: Optional[bool] = None,
) -> CalendarEventItem:
    # 1. Khởi tạo đối tượng kết nối với API Google Calendar
    service = _calendar_client(session)
    # 2. Truy xuất thông tin sự kiện lịch cũ hiện tại từ Google Calendar theo event_id
    existing = service.events().get(calendarId="primary", eventId=event_id).execute()

    # 3. Cập nhật các trường thông tin nếu có sự thay đổi được truyền vào
    if title is not None:
        existing["summary"] = title
    if description is not None:
        existing["description"] = description
    if start is not None:
        # Kiểm tra xem sự kiện cập nhật có phải là sự kiện cả ngày hay không
        is_all_day = all_day if all_day is not None else "date" in existing.get("start", {})
        if is_all_day:
            existing["start"] = {"date": start[:10]}
            end_day = (end or start)[:10]
            existing["end"] = {"date": end_day}
        else:
            existing["start"] = {"dateTime": start, "timeZone": "Asia/Ho_Chi_Minh"}
            existing["end"] = {"dateTime": end or start, "timeZone": "Asia/Ho_Chi_Minh"}

    # 4. Gửi yêu cầu cập nhật sự kiện cũ bằng API update lên Google Calendar
    updated = service.events().update(calendarId="primary", eventId=event_id, body=existing).execute()
    # 5. Định dạng kết quả sau cập nhật về CalendarEventItem
    return _google_event_to_item(updated)


def delete_event(session: Dict[str, Any], event_id: str) -> None:
    # 1. Khởi tạo đối tượng kết nối với API Google Calendar
    service = _calendar_client(session)
    # 2. Thực hiện xóa sự kiện lịch trên Google Calendar dựa trên event_id
    service.events().delete(calendarId="primary", eventId=event_id).execute()
    
    # 3. Dọn dẹp bộ nhớ cache lưu các khóa đồng bộ deadline trong session để cho phép đồng bộ lại sau này nếu cần
    synced = session.get("synced_deadline_keys", {})
    for key, value in list(synced.items()):
        if value == event_id:
            synced.pop(key, None)
    # 4. Lưu lại thay đổi session vào database
    maybe_persist_session(session)


def disconnect_calendar(session: Dict[str, Any]) -> None:
    # Xóa toàn bộ các trường liên quan đến cấu hình kết nối Google OAuth và cache lịch khỏi session khi ngắt kết nối
    session.pop("google_oauth", None)
    session.pop("synced_deadline_keys", None)
    session.pop("last_synced_at", None)
    # Lưu lại thay đổi session đã xóa thông tin kết nối lịch vào database
    maybe_persist_session(session)
