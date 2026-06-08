import hashlib
import re
from email.header import decode_header
from email.utils import parseaddr
from typing import Dict, List, Tuple

from bs4 import BeautifulSoup


def decode_mime_value(value: str) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded: List[str] = []
    for part, encoding in parts:
        if isinstance(part, bytes):
            decoded.append(part.decode(encoding or "utf-8", errors="ignore"))
        else:
            decoded.append(part)
    return "".join(decoded).strip()


def parse_sender(from_header: str) -> Tuple[str, str]:
    sender_name, sender_email = parseaddr(decode_mime_value(from_header))
    sender_email = sender_email.strip().lower()
    if not sender_name and sender_email:
        sender_name = sender_email.split("@", 1)[0]
    if not sender_name:
        sender_name = "Unknown"
    return sender_name, sender_email


def gravatar_url(sender_email: str, size: int = 80) -> str:
    if not sender_email:
        return ""
    digest = hashlib.md5(sender_email.encode("utf-8")).hexdigest()
    return f"https://www.gravatar.com/avatar/{digest}?d=404&s={size}"


def clean_html(html_content: str) -> str:
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        for script in soup(["script", "style"]):
            script.extract()
        text = soup.get_text(separator="\n")
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        return "\n".join(chunk for chunk in chunks if chunk)
    except Exception:
        return html_content


def extract_info(text: str) -> Dict[str, List[str]]:
    info = {"deadline": [], "money": []}
    deadline_keywords = [
        "han",
        "deadline",
        "truoc ngay",
        "ket thuc",
        "den het",
        "het han",
        "submit",
        "due",
    ]

    date_pattern = r"\b(\d{1,2}[\/\-]\d{1,2}(?:[\/\-]\d{2,4})?)\b"
    matches = re.finditer(date_pattern, text)
    seen_dates = set()

    for match in matches:
        date_str = match.group(1)
        if date_str in seen_dates:
            continue
        seen_dates.add(date_str)

        start_idx = max(0, match.start() - 35)
        context_before = text[start_idx : match.start()].lower()
        urgent_keyword = ""

        for keyword in deadline_keywords:
            if keyword in context_before:
                urgent_keyword = keyword
                break

        if urgent_keyword:
            info["deadline"].insert(0, f"[URGENT] {urgent_keyword}: {date_str}")
        else:
            info["deadline"].append(f"Date: {date_str}")

    money_pattern = r"\d{1,3}(?:[.,]\d{3})*(?:\s?trieu|\s?nghin|\s?d|\s?vnd|\s?k)"
    money = re.findall(money_pattern, text, re.IGNORECASE)
    info["money"] = list(set(money))
    return info
