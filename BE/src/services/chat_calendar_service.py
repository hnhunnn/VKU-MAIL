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
    normalized = (text or "").strip()
    if not normalized:
        return False
    if _CALENDAR_QUESTION_RE.search(normalized):
        return False
    return bool(_CALENDAR_INTENT_RE.search(normalized))


def _parse_json_object(raw: str) -> Dict[str, Any]:
    cleaned = (raw or "").strip()
    if not cleaned:
        raise ValueError("Empty model response.")

    try:
        parsed = json.loads(cleaned)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    block = _JSON_BLOCK_RE.search(cleaned)
    if block:
        parsed = json.loads(block.group(1))
        if isinstance(parsed, dict):
            return parsed

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start >= 0 and end > start:
        parsed = json.loads(cleaned[start : end + 1])
        if isinstance(parsed, dict):
            return parsed

    raise ValueError("Could not parse calendar draft JSON.")


def _normalize_start(value: str) -> str:
    cleaned = (value or "").strip()
    if not cleaned:
        return ""
    if "T" in cleaned or " " in cleaned:
        normalized = cleaned.replace(" ", "T")
        if len(normalized) == 16:
            normalized += ":00"
        return normalized
    parsed = parse_deadline_to_date(cleaned)
    if parsed:
        return parsed.isoformat()
    try:
        return date.fromisoformat(cleaned[:10]).isoformat()
    except ValueError:
        return cleaned[:10]


def _fallback_from_email_context(
    instruction: str,
    email_context: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    if not email_context:
        return None

    deadlines = list(email_context.get("deadline") or [])
    start = ""
    if deadlines:
        parsed = parse_deadline_to_date(deadlines[0])
        if parsed:
            start = parsed.isoformat()

    if not start and "deadline" not in instruction.lower():
        return None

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
        "title": subject[:120],
        "description": "\n".join(description_parts),
        "start": start,
        "end": "",
        "all_day": True,
        "summary": "Đã tạo nhắc lịch từ email đã chọn. Kiểm tra ngày trước khi thêm.",
    }


def _build_calendar_prompt(
    student_email: str,
    instruction: str,
    email_context: Optional[Dict[str, Any]] = None,
) -> str:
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
    cleaned = instruction.strip()
    if not cleaned:
        raise ValueError("Instruction cannot be empty.")

    email_context = None
    if focus_imap_id:
        emails = _list_session_emails(session.get("session_token", ""))
        source = _find_email_by_id(emails, focus_imap_id)
        if source is None:
            raise ValueError("Không tìm thấy email đã chọn. Hãy chọn lại email.")
        email_context = _fetch_email_context(session, source)

    if not is_llm_configured():
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("Cần cấu hình OPENROUTER_API_KEY để tạo lịch bằng AI.")

    student_email = session.get("email", "")
    if previous_draft:
        prompt = _build_revision_prompt(student_email, cleaned, previous_draft)
    else:
        prompt = _build_calendar_prompt(student_email, cleaned, email_context)

    try:
        raw = generate_text_with_fallback(
            prompt,
            settings.openrouter_api_key,
            settings.openrouter_model_candidates(),
            base_url=settings.openrouter_base_url,
            app_name=settings.app_name,
        )
        data = _parse_json_object(raw)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Calendar draft JSON parse failed: %s", exc)
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("AI không trả về sự kiện hợp lệ. Hãy nêu rõ tiêu đề và ngày.") from exc

    start = _normalize_start(str(data.get("start", "") or ""))
    if not start:
        fallback = _fallback_from_email_context(cleaned, email_context)
        if fallback and fallback.get("start"):
            return fallback
        raise ValueError("Không xác định được ngày sự kiện. Hãy ghi rõ ngày hoặc chọn email có deadline.")

    all_day = bool(data.get("all_day", True))
    end = _normalize_start(str(data.get("end", "") or "")) if not all_day else (str(data.get("end", "") or "").strip()[:10])

    return {
        "title": str(data.get("title", "") or "Nhắc VKU").strip()[:200],
        "description": str(data.get("description", "") or "").strip(),
        "start": start,
        "end": end,
        "all_day": all_day,
        "summary": str(data.get("summary", "") or "Đã chuẩn bị sự kiện lịch cho bạn.").strip(),
    }
