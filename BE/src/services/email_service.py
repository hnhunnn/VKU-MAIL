import base64

import email

import imaplib

import re

import smtplib

from datetime import datetime, timedelta

from email.header import decode_header

from email.mime.base import MIMEBase

from email.mime.multipart import MIMEMultipart

from email.mime.text import MIMEText

from email import encoders

from email.message import Message

from typing import Any, Dict, List, Optional, Tuple

from urllib.parse import quote



from src.services.session_store import maybe_persist_session
from src.services.classification_service import predict_labels_batch
from src.services.google_oauth_service import (
    credentials_to_store,
    refresh_credentials_if_needed,
)
from src.utils.text_utils import clean_html, extract_info, gravatar_url, parse_sender



BODY_STORE_LIMIT = 4000

CLASSIFY_BODY_LIMIT = 600

IMAP_FETCH_CHUNK = 20

_IMAP_ID_PATTERN = re.compile(r"^(\d+)")





def _xoauth2_string(username: str, access_token: str) -> str:
    return f"user={username}\x01auth=Bearer {access_token}\x01\x01"


def _imap_authenticate(
    mail: imaplib.IMAP4_SSL,
    username: str,
    password: str,
    session: Optional[Dict[str, Any]] = None,
) -> None:
    oauth_data = session.get("google_oauth") if session else None
    if oauth_data and session.get("auth_method") == "google_oauth":
        credentials, refreshed = refresh_credentials_if_needed(oauth_data)
        if refreshed:
            session["google_oauth"] = credentials_to_store(credentials, oauth_data.get("scopes"))
            maybe_persist_session(session)
        auth_string = _xoauth2_string(username, credentials.token or "")
        mail.authenticate("XOAUTH2", lambda _: auth_string.encode())
        return
    mail.login(username, password)


def _smtp_authenticate(
    server: smtplib.SMTP,
    username: str,
    password: str,
    session: Optional[Dict[str, Any]] = None,
) -> None:
    oauth_data = session.get("google_oauth") if session else None
    if oauth_data and session.get("auth_method") == "google_oauth":
        credentials, refreshed = refresh_credentials_if_needed(oauth_data)
        if refreshed:
            session["google_oauth"] = credentials_to_store(credentials, oauth_data.get("scopes"))
            maybe_persist_session(session)
        auth_string = _xoauth2_string(username, credentials.token or "")
        encoded = base64.b64encode(auth_string.encode("utf-8")).decode("utf-8")
        code, response = server.docmd("AUTH", "XOAUTH2 " + encoded)
        if code != 235:
            raise smtplib.SMTPAuthenticationError(code, response)
        return
    server.login(username, password)


def verify_login(username: str, password: str) -> Tuple[bool, str]:
    try:
        # GHI CHÚ: Kết nối để kiểm tra đăng nhập (Verify Login)
        # Trong hàm verify_login, hệ thống khởi tạo kết nối IMAP SSL đến máy chủ Gmail để xác thực tài khoản:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(username, password)
        mail.logout()
        return True, "Login success."
    except Exception:
        return False, "Invalid email or app password."





def _decode_subject(msg: Message) -> str:

    subject, encoding = decode_header(msg.get("Subject", ""))[0]

    if isinstance(subject, bytes):

        return subject.decode(encoding if encoding else "utf-8", errors="ignore")

    return str(subject or "")





def _extract_bodies(msg: Message) -> str:

    body, html_content = "", ""



    if msg.is_multipart():

        for part in msg.walk():

            ctype = part.get_content_type()

            cdisp = str(part.get("Content-Disposition"))

            if "attachment" in cdisp:

                continue

            try:

                payload = part.get_payload(decode=True)

                if not payload:

                    continue

                text = payload.decode(errors="ignore")

            except Exception:

                continue

            if ctype == "text/plain" and not body:

                body = text

            elif ctype == "text/html" and not html_content:

                html_content = text

            if body:

                break

    else:

        ctype = msg.get_content_type()

        try:

            payload = msg.get_payload(decode=True)

            text = payload.decode(errors="ignore") if payload else ""

            if ctype == "text/html":

                html_content = text

            else:

                body = text

        except Exception:

            pass



    if not body.strip() and html_content:

        body = clean_html(html_content)

    if not body.strip():

        body = "(No visible text content)"

    return body[:BODY_STORE_LIMIT]





def _parse_message(msg: Message) -> Dict[str, str]:

    subject = _decode_subject(msg)

    body = _extract_bodies(msg)

    sender_name, sender_email = parse_sender(msg.get("From", ""))

    return {

        "subject": subject,

        "body": body,

        "time": msg.get("Date", ""),

        "sender_name": sender_name,

        "sender_email": sender_email,

    }





def _imap_id_from_fetch_header(header: bytes) -> str:

    match = _IMAP_ID_PATTERN.match(header.decode(errors="ignore").strip())

    return match.group(1) if match else ""





def _batch_fetch_messages(mail: imaplib.IMAP4_SSL, email_ids: List[bytes]) -> Dict[str, Message]:

    messages: Dict[str, Message] = {}

    if not email_ids:

        return messages



    for start in range(0, len(email_ids), IMAP_FETCH_CHUNK):

        chunk = email_ids[start : start + IMAP_FETCH_CHUNK]

        id_set = b",".join(chunk)

        _, data = mail.fetch(id_set, "(RFC822)")

        for item in data:

            if not isinstance(item, tuple) or len(item) < 2:

                continue

            imap_id = _imap_id_from_fetch_header(item[0])

            if not imap_id:

                continue

            messages[imap_id] = email.message_from_bytes(item[1])

    return messages





def _cache_key(days: int, limit: int) -> str:

    return f"{days}:{limit}"





def _get_cache_bucket(session: Optional[Dict[str, Any]], days: int, limit: int) -> Dict[str, Dict]:

    if session is None:

        return {}

    key = _cache_key(days, limit)

    cache = session.setdefault("inbox_cache", {})

    if cache.get("key") != key:

        cache["key"] = key

        cache["by_id"] = {}

    return cache["by_id"]





def _finalize_email(imap_id: str, parsed: Dict[str, str], label: str, confidence: float) -> Dict:
    subject = parsed["subject"]
    body = parsed["body"]
    full_text = f"{subject} {body[:CLASSIFY_BODY_LIMIT]}"
    # GHI CHÚ: Nếu nhãn là 'Urgent', sử dụng Regex trích xuất Deadline và Số tiền từ tiêu đề + trích đoạn nội dung
    extracted = extract_info(full_text) if label == "Urgent" else {"deadline": [], "money": []}
    search_query = f'subject:"{subject}"'
    return {
        "imap_id": imap_id,
        "subject": subject,
        "time": parsed["time"],
        "label": label,
        "confidence": confidence,
        "deadline": extracted["deadline"],
        "money": extracted["money"],
        "gmail_link": f"https://mail.google.com/mail/u/0/#search/{quote(search_query)}",
        "sender_name": parsed["sender_name"],
        "sender_email": parsed["sender_email"],
        "avatar_url": gravatar_url(parsed["sender_email"]),
    }


def _strip_legacy_body(record: Dict[str, Any]) -> Dict[str, Any]:
    """Drop body from older session cache entries."""
    return {key: value for key, value in record.items() if key != "body"}





def fetch_emails(

    username: str,

    password: str,

    limit: int = 50,

    days: int = 7,

    session: Optional[Dict[str, Any]] = None,

) -> List[Dict]:

    # GHI CHÚ: Kết nối để tải danh sách và phân loại Email
    # Trong hàm fetch_emails, hệ thống thiết lập kết nối, xác thực (hỗ trợ cả mật khẩu ứng dụng lẫn Google OAuth), và chọn hộp thư đến (INBOX):
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    _imap_authenticate(mail, username, password, session)
    mail.select("INBOX")



    # GHI CHÚ: Giới hạn thời gian đồng bộ để chỉ lấy các email trong vòng N ngày gần nhất (days=7) để đảm bảo tốc độ tải
    since_date = (datetime.now() - timedelta(days=max(0, days - 1))).strftime("%d-%b-%Y")

    status, messages = mail.search(None, f'(SINCE "{since_date}")')

    if status != "OK":

        mail.close()

        mail.logout()

        return []



    email_ids = messages[0].split()

    latest_ids = list(reversed(email_ids[-limit:]))

    cache_by_id = _get_cache_bucket(session, days, limit)



    missing_ids = [eid for eid in latest_ids if eid.decode() not in cache_by_id]

    fetched_messages = _batch_fetch_messages(mail, missing_ids)



    parsed_rows: List[Tuple[str, Dict[str, str]]] = []

    for eid in missing_ids:

        imap_id = eid.decode()

        msg = fetched_messages.get(imap_id)

        if msg is None:

            continue

        parsed_rows.append((imap_id, _parse_message(msg)))



    if parsed_rows:

        # GHI CHÚ: Chuẩn bị văn bản đầu vào cho bộ phân loại (tiêu đề + một phần nội dung email)
        classify_texts = [f"{row[1]['subject']} {row[1]['body'][:CLASSIFY_BODY_LIMIT]}" for row in parsed_rows]

        # GHI CHÚ: Đưa qua mô hình PhoBERT phân loại nhãn hàng loạt (predict_labels_batch)
        labels = predict_labels_batch(classify_texts)

        for (imap_id, parsed), (label, confidence) in zip(parsed_rows, labels):

            cache_by_id[imap_id] = _finalize_email(imap_id, parsed, label, confidence)

    mail.close()
    mail.logout()

    results = [
        _strip_legacy_body(cache_by_id[eid.decode()])
        for eid in latest_ids
        if eid.decode() in cache_by_id
    ]
    if session is not None:
        maybe_persist_session(session)
    return results


def fetch_email_body(
    username: str,
    password: str,
    imap_id: str,
    session: Optional[Dict[str, Any]] = None,
) -> str:
    # GHI CHÚ: Kết nối để tải nội dung Email chi tiết (Realtime Body Fetch)
    # Trong hàm fetch_email_body (được dùng khi Chatbot cần lấy nội dung chi tiết thời gian thực để làm ngữ cảnh RAG):
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    try:
        _imap_authenticate(mail, username, password, session)
        mail.select("INBOX")
        status, data = mail.fetch(imap_id.encode(), "(RFC822)")
        if status != "OK" or not data or not isinstance(data[0], tuple):
            raise ValueError("Email not found.")
        msg = email.message_from_bytes(data[0][1])
        return _extract_bodies(msg)
    finally:
        try:
            mail.close()
        except Exception:
            pass
        try:
            mail.logout()
        except Exception:
            pass


def send_email(
    username: str,
    password: str,
    to_email: str,
    subject: str,
    body: str,
    attachment_name: Optional[str] = None,
    attachment_base64: Optional[str] = None,
    session: Optional[Dict[str, Any]] = None,
) -> Tuple[bool, str]:
    try:
        msg = MIMEMultipart()
        msg["From"] = username
        msg["To"] = to_email
        msg["Subject"] = subject
        msg.attach(MIMEText(body, "plain", "utf-8"))

        if attachment_name and attachment_base64:
            raw = base64.b64decode(attachment_base64)
            part = MIMEBase("application", "octet-stream")
            part.set_payload(raw)
            encoders.encode_base64(part)
            part.add_header("Content-Disposition", f'attachment; filename="{attachment_name}"')
            msg.attach(part)

        # GHI CHÚ: Kết nối để Gửi Email (SMTP)
        # Trong hàm send_email, thay vì dùng IMAP, hệ thống kết nối tới máy chủ gửi thư của Gmail qua giao thức SMTP (cổng 587) và kích hoạt mã hóa TLS:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        _smtp_authenticate(server, username, password, session)
        server.sendmail(username, to_email, msg.as_string())
        server.quit()
        return True, "Sent successfully."
    except Exception as exc:
        return False, str(exc)

