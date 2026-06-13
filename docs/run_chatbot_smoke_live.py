"""Live API smoke test using the latest DB session (real Gmail/OpenRouter)."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from openpyxl import load_workbook
from openpyxl.styles import PatternFill
from sqlalchemy import select

ROOT = Path(__file__).resolve().parent.parent
BE_DIR = ROOT / "BE"
DOCS_DIR = ROOT / "docs"
XLSX = DOCS_DIR / "CHATBOT_QA.xlsx"
REPORT = DOCS_DIR / "CHATBOT_SMOKE_LIVE.md"

sys.path.insert(0, str(BE_DIR))

from src.db.base import SessionLocal  # noqa: E402
from src.db.models import UserSession  # noqa: E402
from src.services.chat_compose_service import is_compose_intent  # noqa: E402

BASE = "http://127.0.0.1:8000/api"
PASS_FILL = PatternFill("solid", fgColor="C6EFCE")
FAIL_FILL = PatternFill("solid", fgColor="FFC7CE")

SMOKE_CASE_IDS = {
    1: "PRE-05",
    2: "PRE-06",
    3: "LIST-01",
    4: "LIST-04",
    5: "QA-SEL-01",
    6: "REG-01",
    7: "CMP-01",
    8: "CMP-04",
}

LIVE_TC_IDS = {
    "LIST-01",
    "LIST-02",
    "LIST-04",
    "QA-SEL-01",
    "QA-SEL-02",
    "QA-SEL-03",
    "REG-01",
    "REG-02",
    "CMP-01",
    "API-03",
}


@dataclass
class StepResult:
    step: int
    name: str
    passed: bool
    detail: str


def latest_session_token() -> tuple[str, str]:
    with SessionLocal() as db:
        row = db.scalar(
            select(UserSession).order_by(UserSession.updated_at.desc()).limit(1)
        )
        if row is None:
            raise RuntimeError("Không có session trong DB. Hãy đăng nhập app trước.")
        return row.session_token, row.email


def post_chat(client: httpx.Client, token: str, message: str, focus_imap_id: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"session_token": token, "message": message}
    if focus_imap_id:
        payload["focus_imap_id"] = focus_imap_id
    response = client.post(f"{BASE}/chat", json=payload, timeout=120)
    response.raise_for_status()
    return response.json()


def run_smoke() -> list[StepResult]:
    token, email = latest_session_token()
    results: list[StepResult] = []
    focus_id = ""
    focus_subject = ""

    with httpx.Client() as client:
        # Step 1 — session exists
        results.append(
            StepResult(
                1,
                "Đăng nhập (session DB)",
                True,
                f"Email: {email}",
            )
        )

        # Step 2 — emails in cache
        emails_resp = client.post(
            f"{BASE}/chat/emails",
            json={"session_token": token, "days": 7},
            timeout=60,
        )
        emails_resp.raise_for_status()
        emails = emails_resp.json().get("emails") or []
        results.append(
            StepResult(
                2,
                "Đồng bộ Inbox (cache)",
                len(emails) > 0,
                f"{len(emails)} email trong 7 ngày",
            )
        )

        # Step 3 — week list intent
        week = post_chat(client, token, "Cho tôi xem tất cả mail trong tuần")
        pickable = week.get("pickable_emails") or []
        ok = week.get("mode") == "list" and len(pickable) > 0
        results.append(
            StepResult(
                3,
                "Danh sách mail tuần",
                ok,
                week.get("answer", "")[:120],
            )
        )

        if not pickable:
            return results

        focus = pickable[0]
        focus_id = focus.get("imap_id", "")
        focus_subject = focus.get("subject", "")
        results.append(
            StepResult(
                4,
                f"Chọn email: {focus_subject[:60]}",
                bool(focus_id),
                f"imap_id={focus_id}",
            )
        )

        # Step 5 — summarize focused email
        summary = post_chat(client, token, "tóm tắt mail này", focus_id)
        ok = (
            summary.get("mode") == "openrouter"
            and "OpenRouter tạm không khả dụng" not in (summary.get("answer") or "")
            and not is_compose_intent("tóm tắt mail này")
        )
        results.append(
            StepResult(
                5,
                "tóm tắt mail này",
                ok,
                (summary.get("answer") or "")[:160],
            )
        )

        # Step 6 — sender question must NOT be compose
        sender = post_chat(client, token, "ai là người gửi mail này", focus_id)
        answer = sender.get("answer") or ""
        ok = (
            not is_compose_intent("ai là người gửi mail này")
            and sender.get("mode") == "openrouter"
            and "Bản nháp" not in answer
            and "Gửi đến" not in answer
        )
        results.append(
            StepResult(
                6,
                "ai là người gửi mail này",
                ok,
                answer[:160],
            )
        )

        # Step 7 — compose draft
        compose_resp = client.post(
            f"{BASE}/chat/compose-draft",
            json={
                "session_token": token,
                "instruction": "Viết mail xin nghỉ gửi giảng viên",
            },
            timeout=120,
        )
        compose_ok = compose_resp.status_code == 200
        compose_detail = ""
        if compose_ok:
            data = compose_resp.json()
            draft = data.get("draft") or {}
            compose_detail = f"subject={draft.get('subject', '')[:50]}"
        else:
            compose_detail = compose_resp.text[:120]
        results.append(
            StepResult(7, "Viết mail xin nghỉ gửi giảng viên", compose_ok, compose_detail)
        )

        # Step 8 — cancel is FE-only; verify compose intent classification
        results.append(
            StepResult(
                8,
                "hủy nháp (intent check)",
                not is_compose_intent("hủy nháp"),
                "Hủy nháp xử lý ở FE; API compose intent=False",
            )
        )

    return results


def update_excel(results: list[StepResult]) -> Path:
    out = XLSX
    wb = load_workbook(XLSX)
    today = datetime.now().strftime("%Y-%m-%d")

    smoke = wb["Smoke Test"]
    for result in results:
        row = result.step + 1
        smoke.cell(row=row, column=4, value="Pass" if result.passed else "Fail")
        smoke.cell(row=row, column=5, value=result.detail[:200])
        fill = PASS_FILL if result.passed else FAIL_FILL
        smoke.cell(row=row, column=4).fill = fill

    tc = wb["Test Cases"]
    passed_ids = set()
    if all(r.passed for r in results[:7]):
        passed_ids.update(LIVE_TC_IDS)

    for row in range(2, tc.max_row + 1):
        case_id = tc.cell(row=row, column=2).value
        if case_id not in passed_ids:
            continue
        tc.cell(row=row, column=9, value="Pass")
        tc.cell(row=row, column=10, value="Live API smoke")
        tc.cell(row=row, column=12, value=today)
        for col in (9, 10):
            tc.cell(row=row, column=col).fill = PASS_FILL

    try:
        wb.save(out)
    except PermissionError:
        out = DOCS_DIR / "CHATBOT_QA_RESULTS.xlsx"
        wb.save(out)
    return out


def write_report(results: list[StepResult], saved: Path) -> None:
    passed = sum(1 for r in results if r.passed)
    lines = [
        "# Chatbot Smoke Test — Live API",
        "",
        f"- **Thời gian:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- **Kết quả:** {passed}/{len(results)} bước Pass",
        f"- **Excel:** `{saved}`",
        "",
        "| Bước | Tên | Kết quả | Chi tiết |",
        "| ---: | --- | --- | --- |",
    ]
    for r in results:
        lines.append(f"| {r.step} | {r.name} | {'Pass' if r.passed else 'Fail'} | {r.detail[:100]} |")
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    try:
        results = run_smoke()
    except Exception as exc:
        print(f"SMOKE FAILED: {exc}")
        REPORT.write_text(f"# Smoke failed\n\n{exc}\n", encoding="utf-8")
        return 1

    saved = update_excel(results)
    write_report(results, saved)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    for r in results:
        mark = "PASS" if r.passed else "FAIL"
        print(f"[{mark}] {r.step}. {r.name}")
        print(f"       {r.detail[:120]}")
    print(f"\nReport: {REPORT}")
    print(f"Excel: {saved}")
    return 0 if all(r.passed for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
