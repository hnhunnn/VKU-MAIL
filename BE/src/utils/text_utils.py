import re
from typing import Dict, List

from bs4 import BeautifulSoup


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
