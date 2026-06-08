import base64
import email
import imaplib
import smtplib
from datetime import datetime, timedelta
from email.header import decode_header
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email import encoders
from typing import Dict, List, Optional, Tuple
from urllib.parse import quote

from src.services.classification_service import predict_label
from src.utils.text_utils import clean_html, extract_info, gravatar_url, parse_sender


def verify_login(username: str, password: str) -> Tuple[bool, str]:
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(username, password)
        mail.logout()
        return True, "Login success."
    except Exception:
        return False, "Invalid email or app password."


def fetch_emails(username: str, password: str, limit: int = 50, days: int = 7) -> List[Dict]:
    mail = imaplib.IMAP4_SSL("imap.gmail.com")
    mail.login(username, password)
    mail.select("inbox")
    since_date = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
    status, messages = mail.search(None, f'(SINCE "{since_date}")')
    if status != "OK":
        mail.close()
        mail.logout()
        return []

    email_ids = messages[0].split()
    latest_emails = email_ids[-limit:]
    email_list: List[Dict] = []

    for e_id in reversed(latest_emails):
        _, msg_data = mail.fetch(e_id, "(RFC822)")
        for response_part in msg_data:
            if not isinstance(response_part, tuple):
                continue

            msg = email.message_from_bytes(response_part[1])
            subject, encoding = decode_header(msg.get("Subject", ""))[0]
            if isinstance(subject, bytes):
                subject = subject.decode(encoding if encoding else "utf-8", errors="ignore")

            date_sent = msg.get("Date", "")
            body, html_content = "", ""

            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    cdisp = str(part.get("Content-Disposition"))
                    try:
                        payload = part.get_payload(decode=True).decode(errors="ignore")
                    except Exception:
                        payload = ""
                    if ctype == "text/plain" and "attachment" not in cdisp:
                        body += payload
                    elif ctype == "text/html" and "attachment" not in cdisp:
                        html_content += payload
            else:
                ctype = msg.get_content_type()
                try:
                    payload = msg.get_payload(decode=True).decode(errors="ignore")
                    if ctype == "text/html":
                        html_content = payload
                    else:
                        body = payload
                except Exception:
                    pass

            if not body.strip() and html_content:
                body = clean_html(html_content)
            if not body.strip():
                body = "(No visible text content)"

            full_text = f"{subject} {body}"
            label, confidence = predict_label(full_text)
            extracted = extract_info(full_text) if label == "Urgent" else {"deadline": [], "money": []}
            search_query = f'subject:"{subject}"'
            gmail_link = f"https://mail.google.com/mail/u/0/#search/{quote(search_query)}"
            sender_name, sender_email = parse_sender(msg.get("From", ""))

            email_list.append(
                {
                    "subject": subject,
                    "body": body,
                    "time": date_sent,
                    "label": label,
                    "confidence": confidence,
                    "deadline": extracted["deadline"],
                    "money": extracted["money"],
                    "gmail_link": gmail_link,
                    "sender_name": sender_name,
                    "sender_email": sender_email,
                    "avatar_url": gravatar_url(sender_email),
                }
            )

    mail.close()
    mail.logout()
    return email_list


def send_email(
    username: str,
    password: str,
    to_email: str,
    subject: str,
    body: str,
    attachment_name: Optional[str] = None,
    attachment_base64: Optional[str] = None,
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

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(username, password)
        server.sendmail(username, to_email, msg.as_string())
        server.quit()
        return True, "Sent successfully."
    except Exception as exc:
        return False, str(exc)
