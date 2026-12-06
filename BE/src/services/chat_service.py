import logging
import re
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Dict, List, Optional, Tuple

from src.config.settings import settings
from src.utils.date_utils import VN_TZ
from src.repositories import session_repository
from src.services.email_service import fetch_email_body
from src.services.openrouter_service import generate_text_with_fallback

logger = logging.getLogger(__name__)

# Lịch sử chat trong RAM (theo session_token); regex nhận diện intent câu hỏi.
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
_TODAY_BRIEF_INTENT_RE = re.compile(
    r"h[oô]m\s*nay.{0,32}(th[oô]ng\s*b[aá]o|mail|email|tin|gì|gi)"
    r"|(th[oô]ng\s*b[aá]o|mail|email|tin).{0,24}h[oô]m\s*nay"
    r"|c[oó]\s*(mail|email|th[oô]ng\s*b[aá]o).{0,20}h[oô]m\s*nay"
    r"|h[oô]m\s*nay\s+c[oó]\s*(gì|gi|mail|email|th[oô]ng\s*b[aá]o)",
    re.IGNORECASE | re.UNICODE,
)
_URGENT_WEEK_BRIEF_INTENT_RE = re.compile(
    r"(tu[aầ]n|7\s*ng[aà]y).{0,40}(email|mail|th[uư]).{0,32}(kh[aẩ]n|urgent|gấp|gap)"
    r"|(email|mail|th[uư]).{0,32}(kh[aẩ]n|urgent|gấp|gap).{0,24}(tu[aầ]n|7\s*ng[aà]y)"
    r"|(c[oó]|c[ò])\s*(email|mail|th[uư]).{0,32}(kh[aẩ]n|urgent|gấp|gap)"
    r"|(email|mail|th[uư]).{0,24}(kh[aẩ]n|urgent|gấp|gap).{0,16}(n[aà]o|kh[oô]ng)",
    re.IGNORECASE | re.UNICODE,
)
_CALENDAR_TODAY_QUESTION_RE = re.compile(
    r"(?:xem|ki[eể]m\s*tra|li[eê]t\s*k[eê]|có).{0,24}(?:lịch|lich|calendar|sự\s*kiện)"
    r"|(?:lịch|lich|calendar).{0,24}h[oô]m\s*nay",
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
_REPLY_QUOTE_RE = re.compile(r'^\[Trả lời:\s*".*?"\]\s*', re.DOTALL)


def _strip_reply_quote(question: str) -> str:
    """Bỏ prefix [Trả lời: \"...\"] mà FE gắn khi reply tin nhắn."""
    text = (question or "").strip()
    match = _REPLY_QUOTE_RE.match(text)
    if match:
        return text[match.end() :].strip()
    return text


def clear_chat_history(session_token: str) -> None:
    """Xóa lịch sử hội thoại trong RAM khi logout."""
    _CHAT_HISTORY.pop(session_token, None)


def is_llm_configured() -> bool:
    return bool(settings.openrouter_api_key.strip())


def is_week_list_intent(question: str) -> bool:
    """Nhận diện câu hỏi kiểu danh sách mail tuần."""
    normalized = (question or "").strip().lower()
    if not normalized:
        return False
    return bool(_WEEK_LIST_INTENT_RE.search(normalized))


def is_today_brief_intent(question: str) -> bool:
    """Nhận diện câu hỏi thông báo / mail hôm nay (không tính câu về lịch)."""
    normalized = (question or "").strip().lower()
    if not normalized:
        return False
    if _CALENDAR_TODAY_QUESTION_RE.search(normalized):
        return False
    return bool(_TODAY_BRIEF_INTENT_RE.search(normalized))


def is_urgent_week_brief_intent(question: str) -> bool:
    """Nhận diện câu hỏi email khẩn (Urgent) trong tuần."""
    normalized = (question or "").strip().lower()
    if not normalized:
        return False
    if _SUMMARY_QUESTION_RE.search(normalized):
        return False
    return bool(_URGENT_WEEK_BRIEF_INTENT_RE.search(normalized))


def _email_vn_date(email_meta: Dict[str, Any]) -> Optional[date]:
    parsed_time = _parse_email_time(email_meta.get("time", ""))
    if parsed_time is None:
        return None
    return parsed_time.astimezone(VN_TZ).date()


def _filter_emails_for_day(
    emails: List[Dict[str, Any]],
    *,
    day: Optional[date] = None,
    include_spam: bool = False,
) -> List[Dict[str, Any]]:
    """Lọc email thuộc một ngày (mặc định hôm nay), sắp xếp mới nhất trước."""
    target_day = day or datetime.now(VN_TZ).date()
    items: List[Dict[str, Any]] = []

    for email_meta in emails:
        if not include_spam and _is_spam_email(email_meta):
            continue
        email_day = _email_vn_date(email_meta)
        if email_day != target_day:
            continue
        items.append(email_meta)

    items.sort(
        key=lambda item: _parse_email_time(item.get("time", "")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    return items


def _to_pickable_items(emails: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Rút field tối thiểu để FE hiển thị danh sách email chọn được."""
    return [
        {
            "imap_id": item.get("imap_id", ""),
            "subject": item.get("subject", ""),
            "label": item.get("label", "Info"),
            "time": item.get("time", ""),
            "sender_name": item.get("sender_name", ""),
            "sender_email": item.get("sender_email", ""),
        }
        for item in emails
    ]


def build_today_brief_reply(session_token: str) -> Tuple[str, List[Dict[str, str]], str]:
    """Trả danh sách mail hôm nay theo nhóm Urgent/Info — không gọi LLM."""
    emails = _filter_emails_for_day(_list_session_emails(session_token))
    today = datetime.now(VN_TZ).date()
    today_label = today.strftime("%d/%m/%Y")

    if not emails:
        return (
            f"Hôm nay ({today_label}) chưa thấy email thông báo nào trong hộp thư đã đồng bộ. "
            "Hãy đồng bộ Inbox trước, rồi hỏi lại.",
            [],
            "list",
        )

    urgent = [item for item in emails if item.get("label") == "Urgent"]
    info = [item for item in emails if item.get("label") == "Info"]
    other = [item for item in emails if item.get("label") not in {"Urgent", "Info"}]

    lines = [f"Hôm nay ({today_label}) có {len(emails)} email trong hộp thư đã đồng bộ:"]

    def append_group(title: str, group: List[Dict[str, Any]]) -> None:
        """In một nhóm nhãn vào phần trả lời danh sách hôm nay."""
        if not group:
            return
        lines.append("")
        lines.append(f"{title} ({len(group)}):")
        for item in group:
            sender = item.get("sender_name") or item.get("sender_email") or "Không rõ người gửi"
            lines.append(f"• [{item.get('label', 'Info')}] {item.get('subject', '')} — {sender}")

    append_group("Khẩn / Urgent", urgent)
    append_group("Thông tin / Info", info)
    if other:
        append_group("Khác", other)

    lines.append("")
    lines.append("Chọn một email bên dưới để hỏi chi tiết hoặc soạn thư trả lời (tóm tắt, deadline, người gửi…).")
    return "\n".join(lines), _to_pickable_items(emails), "list"


def _filter_emails_in_window(
    emails: List[Dict[str, Any]],
    *,
    days: int = 7,
    label: Optional[str] = None,
    include_spam: bool = False,
) -> List[Dict[str, Any]]:
    """Lọc email trong N ngày gần đây; có thể lọc thêm theo nhãn."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    items: List[Dict[str, Any]] = []

    for email_meta in emails:
        if not include_spam and _is_spam_email(email_meta):
            continue
        if label is not None and email_meta.get("label") != label:
            continue
        parsed_time = _parse_email_time(email_meta.get("time", ""))
        if parsed_time is not None and parsed_time < cutoff:
            continue
        items.append(email_meta)

    items.sort(
        key=lambda item: _parse_email_time(item.get("time", "")) or datetime.min.replace(tzinfo=timezone.utc),
        reverse=True,
    )
    return items


def build_urgent_week_brief_reply(session_token: str, days: int = 7) -> Tuple[str, List[Dict[str, str]], str]:
    """Trả danh sách mail Urgent trong N ngày — không gọi LLM."""
    emails = _filter_emails_in_window(
        _list_session_emails(session_token),
        days=days,
        label="Urgent",
    )
    if not emails:
        return (
            f"Trong {days} ngày gần đây chưa thấy email khẩn (Urgent) nào trong hộp thư đã đồng bộ. "
            "Hãy đồng bộ Inbox trước, rồi hỏi lại.",
            [],
            "list",
        )

    lines = [f"Trong {days} ngày gần đây có {len(emails)} email khẩn (Urgent):"]
    for item in emails:
        sender = item.get("sender_name") or item.get("sender_email") or "Không rõ người gửi"
        lines.append(f"• {item.get('subject', '')} — {sender}")

    lines.append("")
    lines.append("Chọn một email bên dưới để hỏi chi tiết hoặc soạn thư trả lời (tóm tắt, deadline, người gửi…).")
    return "\n".join(lines), _to_pickable_items(emails), "list"


def build_week_list_reply(session_token: str, days: int = 7) -> Tuple[str, List[Dict[str, str]], str]:
    """Trả danh sách mọi mail trong N ngày — không gọi LLM."""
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
    """Tách câu thành tập từ (bỏ từ 1 ký tự) để so khớp email."""
    return {token for token in _WORD_RE.findall((text or "").lower()) if len(token) > 1}


def _list_session_emails(session_token: str) -> List[Dict[str, Any]]:
    """Lấy metadata email đã đồng bộ trong phiên từ DB."""
    return session_repository.list_cached_emails(session_token)


def _score_email(question: str, email_meta: Dict[str, Any]) -> float:
    """Chấm điểm mức liên quan giữa câu hỏi và metadata email."""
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
    """True nếu email được gán nhãn Spam."""
    return (email_meta.get("label") or "").lower() == "spam"


def _pick_relevant_emails(question: str, emails: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    # GHI CHÚ: Để tránh AI bịa thông tin, hệ thống chỉ chọn các email cục bộ có sẵn làm ngữ cảnh (RAG local)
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
    # GHI CHÚ: Tải nội dung thư (body) thời gian thực từ Gmail (realtime IMAP fetch) phục vụ cho LLM, cam kết không lưu body vào database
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
    """Format 4 lượt chat gần nhất thành chuỗi đưa vào prompt LLM."""
    history = _CHAT_HISTORY.get(session_token, [])
    if not history:
        return ""
    lines = []
    for turn in history[-4:]:
        lines.append(f"User: {turn['question']}")
        lines.append(f"Assistant: {turn['answer']}")
    return "\n".join(lines)


def _build_prompt(question: str, contexts: List[Dict[str, Any]], history: str) -> str:
    """Ghép prompt tiếng Việt: quy tắc + lịch sử + context email + câu hỏi."""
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
    """Trả lời rule-based (người gửi / tóm tắt) khi chỉ có 1 email — không cần LLM."""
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
    """Trả lời dự phòng khi không có OpenRouter hoặc LLM lỗi."""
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
    """Parse chuỗi thời gian email (RFC) sang datetime UTC."""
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
    """API danh sách email chọn được trong N ngày (cho /chat/emails)."""
    items = _filter_emails_in_window(_list_session_emails(session_token), days=days)
    return _to_pickable_items(items)


def _find_email_by_id(emails: List[Dict[str, Any]], imap_id: str) -> Optional[Dict[str, Any]]:
    """Tìm metadata email theo imap_id trong cache phiên."""
    for email_meta in emails:
        if email_meta.get("imap_id") == imap_id:
            return email_meta
    return None


def _to_sources(contexts: List[Dict[str, Any]]) -> List[Dict[str, str]]:
    """Rút tối đa 3 nguồn tham khảo (subject, label…) trả về FE."""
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
    """Điểm vào chat Q&A: intent danh sách → chọn email → LLM hoặc fallback."""
    session_token = session.get("session_token", "")
    cleaned_question = question.strip()
    if not cleaned_question:
        raise ValueError("Message cannot be empty.")

    intent_question = _strip_reply_quote(cleaned_question)

    if not focus_imap_id and is_today_brief_intent(intent_question):
        answer, pickable, mode = build_today_brief_reply(session_token)
        return answer, [], mode, pickable

    if not focus_imap_id and is_urgent_week_brief_intent(intent_question):
        answer, pickable, mode = build_urgent_week_brief_reply(session_token)
        return answer, [], mode, pickable

    if not focus_imap_id and is_week_list_intent(intent_question):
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
