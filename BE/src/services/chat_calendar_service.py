import json
import logging
import re
from datetime import date, datetime
from typing import Any, Dict, Optional

from src.config.settings import settings
from src.services.chat_service import _fetch_email_context, _find_email_by_id, _list_session_emails, is_llm_configured
from src.services.openrouter_service import generate_text_with_fallback
from src.utils.date_utils import parse_deadline_to_date

logger = logging.getLogger(__name__)

_CALENDAR_INTENT_RE = re.compile(
    r"(?:ghi|th[eê]m|đặt|dat|tạo|tao|nhắc|nhac|lưu|luu).{0,28}(?:lịch|lich|calendar|sự\s*kiện|su\s*kien)"
    r"|(?:lịch|lich|calendar).{0,28}(?:ghi|th[eê]m|đặt|dat|tạo|tao|nhắc|nhac)"
    r"|deadline.{0,32}(?:lịch|lich|calendar)"
    r"|(?:nhắc|nhac)\s+tôi",
    re.IGNORECASE | re.UNICODE,
)
_CALENDAR_QUESTION_RE = re.compile(
    r"(?:xem|ki[eể]m\s*tra|li[eê]t\s*k[eê]|có).{0,24}(?:lịch|lich|calendar|sự\s*kiện)"
    r"|(?:lịch|lich|calendar).{0,24}(?:hôm\s*nay|tu[aầ]n|tháng|thang).{0,20}(?:có|gì)"
    r"|(?:sự\s*kiện|su\s*kien).{0,20}(?:nào|nao)",
    re.IGNORECASE | re.UNICODE,
)

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def is_calendar_intent(text: str) -> bool:
    # 1. Chuẩn hóa chuỗi nhập từ sinh viên (bỏ khoảng trắng thừa)
    normalized = (text or "").strip()
    # 2. Nếu chuỗi rỗng thì không có ý định tạo lịch
    if not normalized:
        return False
    # 3. Loại trừ các câu hỏi chỉ mang tính chất truy vấn danh sách lịch (ví dụ: "lịch hôm nay có gì")
    if _CALENDAR_QUESTION_RE.search(normalized):
        return False
    # 4. Trả về True nếu khớp Regex nhận diện ý định tạo/nhắc/ghi lịch
    return bool(_CALENDAR_INTENT_RE.search(normalized))


def _parse_json_object(raw: str) -> Dict[str, Any]:
    # Chuẩn hóa chuỗi thô phản hồi từ LLM
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValueError("Empty model response.")

    # Thử phân tích cú pháp JSON trực tiếp từ chuỗi thô
    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Nếu thất bại, thử tìm khối JSON được bao quanh bởi ```json ... ``` hoặc ``` ... ```
    block = _JSON_BLOCK_RE.search(cleaned)
    if block:
        parsed = json.loads(block.group(1))
        if isinstance(parsed, dict):
            return parsed

    # Nếu vẫn thất bại, tìm dấu ngoặc nhọn đầu tiên và cuối cùng để trích xuất JSON
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        parsed = json.loads(cleaned[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    # Ném lỗi nếu không thể phân tích chuỗi thành đối tượng JSON/dict
    raise ValueError("Could not parse calendar draft JSON.")


def _normalize_start(value: str) -> str:
    # Chuẩn hóa chuỗi thời gian đầu vào
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    # Nếu chuỗi chứa ký tự chữ cái T hoặc khoảng trắng (định dạng dateTime)
    if "T" in cleaned or " " in cleaned:
        # Thay thế khoảng trắng bằng chữ T chuẩn hóa thời gian ISO
        normalized = cleaned.replace(" ", "T")
        # Điền thêm giây :00 nếu chuỗi chỉ dài đến phút YYYY-MM-DDTHH:MM
        if len(normalized) == 16:
            normalized += ":00"
        return normalized
    # Nếu chỉ có ngày, thử dùng Regex trong date_utils để trích xuất ngày YYYY-MM-DD
    parsed = parse_deadline_to_date(cleaned)
    if parsed:
        return parsed.isoformat()
    try:
        # Thử ép kiểu 10 ký tự đầu tiên thành định dạng ngày ISO
        return date.fromisoformat(cleaned[:10]).isoformat()
    except ValueError:
        return cleaned[:10]


def _fallback_from_email_context(
    instruction: str,
    email_context: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    # Nếu không có email nào làm ngữ cảnh bổ trợ thì không thể chạy dự phòng
    if not email_context:
        return None

    # Lấy danh sách thời gian hạn chót (deadlines) trích xuất từ metadata email
    deadlines = list(email_context.get("deadline") or [])
    start = ""
    # Nếu email có deadline, phân tích ngày của deadline đầu tiên để làm thời gian bắt đầu
    if deadlines:
        parsed = parse_deadline_to_date(deadlines[0])
        if parsed:
            start = parsed.isoformat()

    # Nếu không tìm thấy ngày bắt đầu và yêu cầu của người dùng cũng không đề cập đến "deadline"
    if not start and "deadline" not in instruction.lower():
        return None

    # Dựng bản nháp lịch tự động từ thông tin người gửi, tiêu đề và trích đoạn nội dung thư
    subject = email_context.get("subject", "Nhắc từ email VKU")
    sender = email_context.get("sender_name", "")
    body_snippet = (email_context.get("body") or "").strip()[:400]
    description_parts = [f"Từ email: {subject}"]
    if sender:
        description_parts.append(f"Người gửi: {sender}")
    if deadlines:
        description_parts.append(f"Hạn: {', '.join(deadlines)}")
    if body_snippet:
        description_parts.append(body_snippet)

    return {
        "title": subject[:120], # Cắt tiêu đề tối đa 120 ký tự
        "description": "\n".join(description_parts), # Nội dung mô tả sự kiện ghép từ thông tin email
        "start": start, # Ngày hạn chót
        "end": "", # Để trống ngày kết thúc cho sự kiện cả ngày
        "all_day": True, # Đặt là sự kiện cả ngày
        "summary": "Đã tạo nhắc lịch từ email đã chọn. Kiểm tra ngày trước khi thêm.",
    }


def _build_calendar_prompt(
    student_email: str,
    instruction: str,
    email_context: Optional[Dict[str, Any]] = None,
) -> str:
    # GHI CHÚ: Tạo Prompt chi tiết gửi cho LLM. Prompt yêu cầu LLM phân tích ngôn ngữ tự nhiên từ sinh viên, kết hợp với ngữ cảnh email đang chọn (nếu có) để trả về một chuỗi JSON chứa đúng các khóa: title, description, start, end, all_day, summary.
    today = date.today().isoformat()
    context_block = ""
    if email_context:
        deadlines = ", ".join(email_context.get("deadline") or []) or "không có"
        context_block = (
            "\nEMAIL THAM CHIẾU:\n"
            f"Tiêu đề: {email_context.get('subject', '')}\n"
            f"Người gửi: {email_context.get('sender_name', '')}\n"
            f"Deadline metadata: {deadlines}\n"
            f"Nội dung: {(email_context.get('body') or '').strip()[:800] or '(không có)'}\n"
        )

    return (
        "Bạn là trợ lý lịch cho sinh viên VKU.\n"
        "Nhiệm vụ: tạo bản nháp sự kiện Google Calendar từ yêu cầu sinh viên.\n"
        "QUY TẮC:\n"
        "1. Trả về ĐÚNG một object JSON hợp lệ, không thêm markdown.\n"
        "2. Keys bắt buộc: title, description, start, end, all_day, summary.\n"
        "3. start: ISO date YYYY-MM-DD (all_day=true) hoặc ISO datetime YYYY-MM-DDTHH:MM:SS.\n"
        "4. end: để rỗng nếu all_day=true; nếu có giờ thì end sau start.\n"
        "5. all_day: true cho deadline/cả ngày; false nếu có giờ cụ thể.\n"
        "6. summary: 1-2 câu tiếng Việt giải thích sự kiện sắp thêm.\n"
        f"7. Hôm nay: {today} (Asia/Ho_Chi_Minh). Suy luận năm từ email nếu thiếu.\n"
        f"\nSinh viên: {student_email}\n"
        f"{context_block}\n"
        f"YÊU CẦU: {instruction}\n\n"
        "JSON:"
    )


def _build_revision_prompt(
    student_email: str,
    instruction: str,
    previous_draft: Dict[str, Any],
) -> str:
    return (
        "Bạn là trợ lý lịch cho sinh viên VKU.\n"
        "CẬP NHẬT bản nháp sự kiện calendar theo yêu cầu mới.\n"
        "Trả về JSON với keys: title, description, start, end, all_day, summary.\n"
        f"\nSinh viên: {student_email}\n\n"
        "BẢN NHÁP HIỆN TẠI:\n"
        f"- title: {previous_draft.get('title', '')}\n"
        f"- description: {previous_draft.get('description', '')}\n"
        f"- start: {previous_draft.get('start', '')}\n"
        f"- end: {previous_draft.get('end', '')}\n"
        f"- all_day: {previous_draft.get('all_day', True)}\n\n"
        f"YÊU CẦU CHỈNH SỬA: {instruction}\n\n"
        "JSON:"
    )


def draft_calendar_event(
    session: Dict[str, Any],
    instruction: str,
    focus_imap_id: Optional[str] = None,
    previous_draft: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    # Loại bỏ khoảng trắng ở yêu cầu nhập của sinh viên
    cleaned = instruction.strip()
    if not cleaned:
        raise ValueError("Instruction cannot be empty.")

    email_context = None
    # 1. Nếu sinh viên đang chọn một email cụ thể để trích xuất lịch
    if focus_imap_id:
        # Lấy danh sách email đã lưu trong phiên làm việc
        emails = _list_session_emails(session.get("session_token", ""))
        # Tìm email tương ứng trong danh sách theo imap_id
        source = _find_email_by_id(emails, focus_imap_id)
        if source is None:
            raise ValueError("Không tìm thấy email đã chọn. Hãy chọn lại email.")
        # Tải nội dung chi tiết của thư từ Gmail làm ngữ cảnh context
        email_context = _fetch_email_context(session, source)

    # 2. Kiểm tra nếu chưa cấu hình OpenRouter API Key
    if not is_llm_configured():
        # Gọi luồng xử lý dự phòng không cần AI từ thông tin email có sẵn
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("Cần cấu hình OPENROUTER_API_KEY để tạo lịch bằng AI.")

    # Lấy địa chỉ email sinh viên làm định danh trong Prompt
    student_email = session.get("email", "")
    # 3. Xác định việc tạo nháp mới hoàn toàn hay chỉnh sửa lại bản nháp đã có trước đó
    if previous_draft:
        prompt = _build_revision_prompt(student_email, cleaned, previous_draft)
    else:
        prompt = _build_calendar_prompt(student_email, cleaned, email_context)

    try:
        # 4. Gửi Prompt yêu cầu đến dịch vụ LLM qua OpenRouter để trích xuất JSON
        raw = generate_text_with_fallback(
            prompt,
            settings.openrouter_api_key,
            settings.openrouter_model_candidates(),
            base_url=settings.openrouter_base_url,
            app_name=settings.app_name,
        )
        # 5. Phân tích kết quả thô nhận về sang cấu trúc Dictionary
        data = _parse_json_object(raw)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Calendar draft JSON parse failed: %s", exc)
        # Nếu LLM lỗi, thực hiện cơ chế dự phòng thủ công từ email
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("AI không trả về sự kiện hợp lệ. Hãy nêu rõ tiêu đề và ngày.") from exc

    # 6. Chuẩn hóa ngày bắt đầu trích xuất được
    start = _normalize_start(str(data.get("start", "") or ""))
    if not start:
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("Không xác định được ngày sự kiện. Hãy ghi rõ ngày hoặc chọn email có deadline.")

    all_day = bool(data.get("all_day", True))
    # 7. Chuẩn hóa ngày kết thúc phụ thuộc vào trạng thái all_day
    end = _normalize_start(str(data.get("end", "") or "")) if not all_day else (str(data.get("end", "") or "").strip()[:10])

    # 8. Trả về đối tượng bản nháp hoàn chỉnh sau xử lý
    return {
        "title": str(data.get("title", "") or "Nhắc VKU").strip()[:200], # Tiêu đề nháp tối đa 200 ký tự
        "description": str(data.get("description", "") or "").strip(), # Nội dung mô tả nháp
        "start": start,
        "end": end,
        "all_day": all_day,
        "summary": str(data.get("summary", "") or "Đã chuẩn bị sự kiện lịch cho bạn.").strip(), # Câu tóm tắt AI phản hồi
    }
