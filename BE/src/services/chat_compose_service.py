import json
import logging
import re
from typing import Any, Dict, Optional

from src.config.settings import settings
from src.services.chat_service import _fetch_email_context, _find_email_by_id, _list_session_emails, is_llm_configured
from src.services.openrouter_service import generate_text_with_fallback
from src.services.profile_service import normalize_profile, profile_prompt_block

logger = logging.getLogger(__name__)

# Regex: phân biệt "soạn mail" vs câu hỏi thông tin (tóm tắt, ai gửi…).
_COMPOSE_INTENT_RE = re.compile(
    r"(?:viết|vi[eê]t|soạn|so[aạ]n|t[aạ]o|draft|compose|nhờ).{0,40}(?:mail|email|th[uư])"
    r"|(?:mail|email|th[uư]).{0,30}(?:cho|đến|tr[aả]\s*lời|reply)"
    r"|(?:^|\s)(?:hãy\s+|giúp\s+(?:em\s+)?|muốn\s+)?g[uử]i\s+(?:mail|email)",
    re.IGNORECASE | re.UNICODE,
)
_CHAT_INFO_QUESTION_RE = re.compile(
    r"ai\s+(là\s+|la\s+)?(người|nguoi)?\s*(gửi|gui|sender|from)"
    r"|(người|nguoi)\s*(gửi|gui|sender|from)"
    r"|(mail|email|th[uư])\s*n[aà]y\s*(ai|là\s*g[iì]|noi\s*gi)"
    r"|t[oó]m\s*t[aắ]t|tom\s*tat"
    r"|n[oộ]i\s*dung|noi\s*dung"
    r"|hỏi\s*về"
    r"|deadline|hạn\s*nào",
    re.IGNORECASE | re.UNICODE,
)

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def is_compose_intent(text: str) -> bool:
    """True nếu câu là yêu cầu soạn/gửi mail (không phải hỏi thông tin email)."""
    normalized = (text or "").strip()
    if not normalized:
        return False
    if _CHAT_INFO_QUESTION_RE.search(normalized):
        return False
    return bool(_COMPOSE_INTENT_RE.search(normalized))


def _parse_json_object(raw: str) -> Dict[str, Any]:
    """Parse JSON từ output LLM (thuần, markdown block, hoặc object lẫn text)."""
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

    raise ValueError("Could not parse compose draft JSON.")


def _build_revision_prompt(
    student_email: str,
    instruction: str,
    previous_draft: Dict[str, str],
    student_profile: Optional[Dict[str, str]] = None,
) -> str:
    """Prompt cập nhật bản nháp email đã có theo yêu cầu mới của sinh viên."""
    profile_block = profile_prompt_block(normalize_profile(student_profile), student_email)
    return (
        "Bạn là trợ lý soạn email cho sinh viên VKU.\n"
        "Nhiệm vụ: CẬP NHẬT bản nháp email hiện có theo yêu cầu mới của sinh viên.\n"
        "QUY TẮC:\n"
        "1. Trả về ĐÚNG một object JSON hợp lệ, không thêm markdown.\n"
        "2. Keys bắt buộc: to_email, to_name, subject, body, summary.\n"
        "3. Giữ nguyên phần không được yêu cầu thay đổi.\n"
        "4. Nếu sinh viên chỉ bổ sung người nhận, cập nhật to_email/to_name và giữ subject/body trừ khi cần chỉnh nhẹ.\n"
        "5. summary: 1-2 câu giải thích ngắn về thay đổi vừa thực hiện.\n"
        f"\n{profile_block}\n\n"
        "BẢN NHÁP HIỆN TẠI:\n"
        f"- to_email: {previous_draft.get('to_email', '')}\n"
        f"- to_name: {previous_draft.get('to_name', '')}\n"
        f"- subject: {previous_draft.get('subject', '')}\n"
        f"- body: {previous_draft.get('body', '')}\n\n"
        f"YÊU CẦU CHỈNH SỬA: {instruction}\n\n"
        "JSON:"
    )


def _reply_subject(original_subject: str) -> str:
    """Tiêu đề Re: cho email trả lời."""
    subject = (original_subject or "").strip()
    if not subject:
        return "Re:"
    if subject.lower().startswith("re:"):
        return subject
    return f"Re: {subject}"


def _apply_reply_defaults(
    draft: Dict[str, str],
    reply_context: Dict[str, Any],
) -> Dict[str, str]:
    """Gán người nhận / tiêu đề Re: khi soạn thư trả lời email gốc."""
    sender_email = str(reply_context.get("sender_email", "") or "").strip()
    sender_name = str(reply_context.get("sender_name", "") or "").strip()
    original_subject = str(reply_context.get("subject", "") or "").strip()

    if sender_email:
        draft["to_email"] = sender_email
    elif not draft.get("to_email"):
        draft["to_email"] = ""

    if sender_name:
        draft["to_name"] = sender_name

    if original_subject:
        current_subject = str(draft.get("subject", "") or "").strip()
        if not current_subject or current_subject.lower() in {
            "xác nhận thông tin sinh viên",
            "thư xác nhận",
            "xác nhận",
        }:
            draft["subject"] = _reply_subject(original_subject)
        elif "re:" not in current_subject.lower():
            draft["subject"] = _reply_subject(current_subject)

    return draft


def _build_compose_prompt(
    student_email: str,
    instruction: str,
    reply_context: Optional[Dict[str, Any]] = None,
    student_profile: Optional[Dict[str, str]] = None,
) -> str:
    """Prompt soạn email mới; có thể kèm context email gốc khi trả lời/reply."""
    reply_block = ""
    reply_rules = ""
    if reply_context:
        reply_block = (
            "\nEMAIL GỐC (sinh viên muốn TRẢ LỜI email này):\n"
            f"Tiêu đề: {reply_context.get('subject', '')}\n"
            f"Người gửi: {reply_context.get('sender_name', '')} <{reply_context.get('sender_email', '')}>\n"
            f"Thời gian: {reply_context.get('time', '')}\n"
            f"Nội dung: {reply_context.get('body', '').strip() or '(không có)'}\n"
        )
        reply_rules = (
            "6. Đây là email TRẢ LỜI — to_email PHẢI là sender_email, to_name PHẢI là sender_name của email gốc.\n"
            "7. subject: Re: + tiêu đề email gốc (không lặp Re:).\n"
            "8. body: tham chiếu nội dung email gốc và đáp ứng yêu cầu sinh viên "
            "(vd. xác nhận đồng ý/từ chối/báo đã nhận), không viết thư xác nhận thông tin cá nhân chung chung.\n"
        )

    profile_block = profile_prompt_block(normalize_profile(student_profile), student_email)

    return (
        "Bạn là trợ lý soạn email cho sinh viên VKU.\n"
        "Nhiệm vụ: soạn email chính thức, lịch sự, tiếng Việt.\n"
        "QUY TẮC:\n"
        "1. Trả về ĐÚNG một object JSON hợp lệ, không thêm markdown.\n"
        "2. Keys bắt buộc: to_email, to_name, subject, body, summary.\n"
        "3. to_email: email người nhận nếu suy ra được, không thì để chuỗi rỗng.\n"
        "4. body: email hoàn chỉnh, có kính ngữ, kết thúc bằng chữ ký sinh viên.\n"
        "5. summary: 1-2 câu giải thích ngắn. Nếu thiếu người nhận, nhắc sinh viên có thể bổ sung sau.\n"
        f"{reply_rules}"
        f"\n{profile_block}\n"
        f"{reply_block}\n"
        f"YÊU CẦU CỦA SINH VIÊN: {instruction}\n\n"
        "JSON:"
    )


def draft_compose_email(
    session: Dict[str, Any],
    instruction: str,
    reply_to_imap_id: Optional[str] = None,
    previous_draft: Optional[Dict[str, str]] = None,
) -> Dict[str, str]:
    """Gọi OpenRouter soạn/sửa nháp thư; trả to_email, subject, body, summary."""
    if not is_llm_configured():
        raise ValueError("Cần cấu hình OPENROUTER_API_KEY để soạn email bằng AI.")

    cleaned = instruction.strip()
    if not cleaned:
        raise ValueError("Instruction cannot be empty.")

    student_email = session.get("email", "")
    # GHI CHÚ: Lấy hồ sơ sinh viên (StudentProfile) bao gồm Tên, MSSV, Lớp để tự động điền chữ ký/nội dung thư học vụ
    student_profile = session.get("student_profile")
    reply_context: Optional[Dict[str, Any]] = None
    if previous_draft:
        prompt = _build_revision_prompt(student_email, cleaned, previous_draft, student_profile)
    else:
        if reply_to_imap_id:
            emails = _list_session_emails(session.get("session_token", ""))
            source = _find_email_by_id(emails, reply_to_imap_id)
            if source is None:
                raise ValueError("Không tìm thấy email tham chiếu. Hãy chọn lại email.")
            reply_context = _fetch_email_context(session, source)
        # GHI CHÚ: Dựng prompt tích hợp thông tin mẫu thư học vụ VKU và hồ sơ cá nhân sinh viên
        prompt = _build_compose_prompt(student_email, cleaned, reply_context, student_profile)
    # GHI CHÚ: Gọi LLM qua OpenRouter API để soạn thảo email và trả về dạng JSON (to_email, subject, body, summary)
    raw = generate_text_with_fallback(
        prompt,
        settings.openrouter_api_key,
        settings.openrouter_model_candidates(),
        base_url=settings.openrouter_base_url,
        app_name=settings.app_name,
    )

    try:
        data = _parse_json_object(raw)
    except (ValueError, json.JSONDecodeError) as exc:
        logger.warning("Compose draft JSON parse failed: %s | raw=%s", exc, raw[:400])
        raise ValueError("AI không trả về bản nháp hợp lệ. Hãy thử mô tả rõ hơn người nhận và mục đích.") from exc

    draft = {
        "to_email": str(data.get("to_email", "") or "").strip(),
        "to_name": str(data.get("to_name", "") or "").strip(),
        "subject": str(data.get("subject", "") or "").strip(),
        "body": str(data.get("body", "") or "").strip(),
        "summary": str(data.get("summary", "") or "Đã soạn bản nháp email cho bạn.").strip(),
    }
    if reply_context:
        draft = _apply_reply_defaults(draft, reply_context)
        if draft["to_email"]:
            draft["summary"] = (
                f"Đã soạn thư trả lời «{reply_context.get('subject', '')}» "
                f"gửi {draft['to_name'] or draft['to_email']}."
            )
    return draft
