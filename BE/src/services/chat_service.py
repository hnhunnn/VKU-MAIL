import logging
import re
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple

from src.config.settings import settings
from src.repositories import session_repository
from src.services.email_service import fetch_email_body
from src.services.openrouter_service import generate_text_with_fallback

logger = logging.getLogger(__name__)

_CHAT_HISTORY: Dict[str, List[Dict[str, str]]] = {}
MAX_HISTORY = 8
MAX_CONTEXT_EMAILS = 5
BODY_SNIPPET_LIMIT = 1200

_WORD_RE = re.compile(r"[\w]+", re.UNICODE)
_WEEK_LIST_INTENT_RE = re.compile(
    r"(danh\s*s[aá]ch|li[eê]t\s*k[eê]|xem|hi[eê]n|show|list).{0,24}(mail|email|th[uư])"
    r"|(mail|email).{0,24}(tu[aầ]n|week|7\s*ng[aà]y)"
    r"|t[aấ]t\s*c[aả]\s*(mail|email)",
    re.IGNORECASE | re.UNICODE,
)
_SENDER_QUESTION_RE = re.compile(
    r"(ai|người|nguoi|địa\s*chỉ|dia\s*chi).{0,20}(gửi|gui|sender|from)"
    r"|(gửi|gui|sender|from).{0,20}(ai|từ\s*đâu|tu\s*day|đâu|day)"
    r"|người\s*gửi|nguoi\s*gui",
    re.IGNORECASE | re.UNICODE,
)
_SUMMARY_QUESTION_RE = re.compile(
    r"t[oó]m\s*t[aắ]t|tom\s*tat|t[oó]m\s*l[aướ]c|tom\s*luoc|n[oộ]i\s*dung|noi\s*dung|"
    r"n[oó]i\s*g[iì]|noi\s*gi|email\s*n[aà]y\s*(l[aà]|n[oó]i)|mail\s*n[aà]y",
    re.IGNORECASE | re.UNICODE,
)


def clear_chat_history(session_token: str) -> None:
    _CHAT_HISTORY.pop(session_token, None)


def is_llm_configured() -> bool:
    return bool(settings.openrouter_api_key.strip())


def is_week_list_intent(question: str) -> bool:
    normalized = (question or "").strip().lower()
    if not normalized:
        return False
    return bool(_WEEK_LIST_INTENT_RE.search(normalized))


def build_week_list_reply(session_token: str, days: int = 7) -> Tuple[str, List[Dict[str, str]], str]:
    emails = list_pickable_emails(session_token, days)
    if not emails:
        return (
            "Chưa có email nào trong khoảng thời gian này. Hãy đồng bộ Inbox trước.",
            [],
            "list",
        )
    return (
        f"Có {len(emails)} email trong {days} ngày gần đây. Chọn một email bên dưới để hỏi chi tiết:",
        emails,
        "list",
    )


def _tokenize(text: str) -> set[str]:
    return {token for token in _WORD_RE.findall((text or "").lower()) if len(token) > 1}


def _list_session_emails(session_token: str) -> List[Dict[str, Any]]:
    return session_repository.list_cached_emails(session_token)


def _score_email(question: str, email_meta: Dict[str, Any]) -> float:
    question_tokens = _tokenize(question)
    if not question_tokens:
        return 0.0

    subject = email_meta.get("subject", "")
    sender = email_meta.get("sender_name", "")
    deadlines = " ".join(email_meta.get("deadline") or [])
    haystack = f"{subject} {sender} {deadlines} {email_meta.get('label', '')}"
    email_tokens = _tokenize(haystack)

    overlap = len(question_tokens & email_tokens)
    score = float(overlap)

    if email_meta.get("label") == "Urgent":
        score += 1.5

    lowered_question = question.lower()
    for deadline in email_meta.get("deadline") or []:
        if deadline and deadline.lower() in lowered_question:
            score += 4.0

    if any(token in subject.lower() for token in question_tokens):
        score += 2.0

    return score


def _is_spam_email(email_meta: Dict[str, Any]) -> bool:
    return (email_meta.get("label") or "").lower() == "spam"


def _pick_relevant_emails(question: str, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not emails:
        return []

    pool = emails
    if "spam" not in question.lower():
        non_spam = [item for item in emails if not _is_spam_email(item)]
        if non_spam:
            pool = non_spam

    ranked = sorted(
        pool,
        key=lambda item: (_score_email(question, item), item.get("confidence", 0.0)),
        reverse=True,
    )
    top_score = _score_email(question, ranked[0])
    if top_score <= 0:
        urgent = [item for item in ranked if item.get("label") == "Urgent"]
        return (urgent or ranked)[:MAX_CONTEXT_EMAILS]

    selected = [item for item in ranked if _score_email(question, item) > 0]
    return (selected or ranked)[:MAX_CONTEXT_EMAILS]


def _fetch_email_context(
    session: Dict[str, Any],
    email_meta: Dict[str, Any],
) -> Dict[str, Any]:
    imap_id = email_meta.get("imap_id", "")
    body = ""
    if imap_id:
        try:
            body = fetch_email_body(
                session["email"],
                session.get("gmail_app_password", ""),
                imap_id,
                session,
            )
        except Exception as exc:
            logger.warning("Could not fetch body for imap_id=%s: %s", imap_id, exc)

    return {
        "imap_id": imap_id,
        "subject": email_meta.get("subject", ""),
        "label": email_meta.get("label", "Info"),
        "time": email_meta.get("time", ""),
        "deadline": list(email_meta.get("deadline") or []),
        "money": list(email_meta.get("money") or []),
        "sender_name": email_meta.get("sender_name", ""),
        "sender_email": email_meta.get("sender_email", ""),
        "body": (body or "")[:BODY_SNIPPET_LIMIT],
    }


def _format_history(session_token: str) -> str:
    history = _CHAT_HISTORY.get(session_token, [])
    if not history:
        return ""
    lines = []
    for turn in history[-4:]:
        lines.append(f"User: {turn['question']}")
        lines.append(f"Assistant: {turn['answer']}")
    return "\n".join(lines)


def _build_prompt(question: str, contexts: List[Dict[str, Any]], history: str) -> str:
    context_blocks = []
    for index, ctx in enumerate(contexts, start=1):
        deadlines = ", ".join(ctx.get("deadline") or []) or "không có"
        money = ", ".join(ctx.get("money") or []) or "không có"
        context_blocks.append(
            "\n".join(
                [
                    f"[Email {index}]",
                    f"Tiêu đề: {ctx.get('subject', '')}",
                    f"Người gửi: {ctx.get('sender_name', '')} <{ctx.get('sender_email', '')}>",
                    f"Thời gian: {ctx.get('time', '')}",
                    f"Nhãn AI: {ctx.get('label', 'Info')}",
                    f"Deadline: {deadlines}",
                    f"Số tiền: {money}",
                    f"Nội dung: {ctx.get('body', '').strip() or '(không tải được nội dung)'}",
                ]
            )
        )

    history_block = f"\n\nLỊCH SỬ HỘI THOẠI:\n{history}" if history else ""

    focused_note = ""
    if len(contexts) == 1:
        focused_note = (
            "Sinh viên đang hỏi về MỘT email cụ thể đã chọn. "
            "Chỉ trả lời dựa trên email đó.\n"
        )

    return (
        "Bạn là VKU Student Assistant — trợ lý email học vụ cho sinh viên VKU.\n"
        "QUY TẮC BẮT BUỘC:\n"
        f"{focused_note}"
        "1. Chỉ trả lời dựa trên EMAIL CONTEXT bên dưới.\n"
        "2. Không bịa thông tin. Nếu không có trong context, nói rõ là không thấy trong email.\n"
        "3. Trích dẫn tiêu đề email khi trả lời.\n"
        "4. Trả lời tiếng Việt, ngắn gọn, dễ hiểu.\n"
        f"{history_block}\n\n"
        f"EMAIL CONTEXT:\n{chr(10).join(context_blocks) if context_blocks else '(Chưa có email nào)'}\n\n"
        f"CÂU HỎI CỦA SINH VIÊN: {question}\n\n"
        "TRẢ LỜI:"
    )


def _focused_metadata_answer(question: str, ctx: Dict[str, Any]) -> Optional[str]:
    subject = ctx.get("subject", "")
    sender_name = ctx.get("sender_name", "").strip()
    sender_email = ctx.get("sender_email", "").strip()
    body = (ctx.get("body") or "").strip()

    if _SENDER_QUESTION_RE.search(question):
        if sender_name and sender_email:
            return f"Người gửi email \"{subject}\" là {sender_name} ({sender_email})."
        if sender_name:
            return f"Người gửi email \"{subject}\" là {sender_name}."
        if sender_email:
            return f"Người gửi email \"{subject}\" là {sender_email}."
        return f"Tôi không thấy thông tin người gửi trong email \"{subject}\"."

    if _SUMMARY_QUESTION_RE.search(question):
        lines = [f"Tóm tắt email \"{subject}\":"]
        if sender_name:
            lines.append(f"- Người gửi: {sender_name}")
        if ctx.get("deadline"):
            lines.append(f"- Hạn: {', '.join(ctx['deadline'])}")
        if body:
            snippet = body.replace("\r", "").strip()
            if len(snippet) > 500:
                snippet = snippet[:500].rsplit(" ", 1)[0] + "..."
            lines.append(f"- Nội dung chính: {snippet}")
        else:
            lines.append("- Không tải được nội dung email từ Gmail lúc này.")
        return "\n".join(lines)

    return None


def _fallback_answer(question: str, contexts: List[Dict[str, Any]]) -> str:
    if not contexts:
        return (
            "Tôi chưa có email nào trong phiên làm việc. "
            "Hãy vào Inbox và bấm đồng bộ hộp thư trước khi hỏi."
        )

    if len(contexts) == 1:
        focused = _focused_metadata_answer(question, contexts[0])
        if focused:
            return focused

    lines = [
        "Tôi tìm thấy các email có thể liên quan (chế độ tóm tắt, OpenRouter tạm không khả dụng):",
        "",
    ]
    for ctx in contexts[:3]:
        lines.append(f"• [{ctx.get('label', 'Info')}] {ctx.get('subject', '')} ({ctx.get('time', '')})")
        if ctx.get("deadline"):
            lines.append(f"  Hạn: {', '.join(ctx['deadline'])}")
        if ctx.get("body"):
            snippet = ctx["body"].strip().replace("\n", " ")
            if snippet:
                lines.append(f"  Trích đoạn: {snippet[:220]}...")
        lines.append("")

    if not is_llm_configured():
        lines.append("Gợi ý: thêm OPENROUTER_API_KEY vào BE/.env để có câu trả lời tự nhiên hơn.")

    return "\n".join(lines).strip()


def _parse_email_time(time_value: str) -> Optional[datetime]:
    if not time_value:
        return None
    try:
        parsed = parsedate_to_datetime(time_value)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    except (TypeError, ValueError):
        return None


def list_pickable_emails(session_token: str, days: int = 7) -> List[Dict[str, str]]:
    emails = _list_session_emails(session_token)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items: List[Dict[str, Any]] = []

    for email_meta in emails:
        if _is_spam_email(email_meta):
            continue
        parsed_time = _parse_email_time(email_meta.get("time", ""))
        if parsed_time is not None and parsed_time < cutoff:
            continue
        items.append(email_meta)

    items.sort(
        key=lambda item: _parse_email_time(item.get("time", "")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )

    return [
        {
            "imap_id": item.get("imap_id", ""),
            "subject": item.get("subject", ""),
            "label": item.get("label", "Info"),
            "time": item.get("time", ""),
            "sender_name": item.get("sender_name", ""),
        }
        for item in items
    ]


def _find_email_by_id(emails: List[Dict[str, Any]], imap_id: str) -> Optional[Dict[str, Any]]:
    for email_meta in emails:
        if email_meta.get("imap_id") == imap_id:
            return email_meta
    return None


def _to_sources(contexts: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    sources = [
        {
            "imap_id": ctx.get("imap_id", ""),
            "subject": ctx.get("subject", ""),
            "label": ctx.get("label", "Info"),
            "time": ctx.get("time", ""),
        }
        for ctx in contexts
        if not _is_spam_email(ctx)
    ]
    return sources[:3]


def answer_question(
    session: Dict[str, Any],
    question: str,
    focus_imap_id: Optional[str] = None,
) -> Tuple[str, List[Dict[str, str]], str, List[Dict[str, str]]]:
    session_token = session.get("session_token", "")
    cleaned_question = question.strip()
    if not cleaned_question:
        raise ValueError("Message cannot be empty.")

    if not focus_imap_id and is_week_list_intent(cleaned_question):
        answer, pickable, mode = build_week_list_reply(session_token)
        return answer, [], mode, pickable

    emails = _list_session_emails(session_token)
    if focus_imap_id:
        focused = _find_email_by_id(emails, focus_imap_id)
        if focused is None:
            raise ValueError("Không tìm thấy email đã chọn. Hãy đồng bộ hộp thư và chọn lại.")
        selected = [focused]
    else:
        selected = _pick_relevant_emails(cleaned_question, emails)
    contexts = [_fetch_email_context(session, meta) for meta in selected]

    mode = "openrouter" if is_llm_configured() else "metadata"
    answer = ""

    if is_llm_configured():
        try:
            prompt = _build_prompt(cleaned_question, contexts, _format_history(session_token))
            answer = generate_text_with_fallback(
                prompt,
                settings.openrouter_api_key,
                settings.openrouter_model_candidates(),
                base_url=settings.openrouter_base_url,
                app_name=settings.app_name,
            )
        except Exception as exc:
            logger.warning("OpenRouter chat failed, using fallback: %s", exc)
            answer = _fallback_answer(cleaned_question, contexts)
            mode = "metadata"
    else:
        answer = _fallback_answer(cleaned_question, contexts)

    if session_token:
        history = _CHAT_HISTORY.setdefault(session_token, [])
        history.append({"question": cleaned_question, "answer": answer})
        if len(history) > MAX_HISTORY:
            del history[:-MAX_HISTORY]

    return answer, _to_sources(contexts), mode, []
