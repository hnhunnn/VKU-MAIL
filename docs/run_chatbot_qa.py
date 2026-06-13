"""Run chatbot QA tests and write results to Excel + markdown report."""

from __future__ import annotations

import subprocess
import sys
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parent.parent
BE_DIR = ROOT / "BE"
DOCS_DIR = ROOT / "docs"
XLSX = DOCS_DIR / "CHATBOT_QA.xlsx"
REPORT = DOCS_DIR / "CHATBOT_QA_RESULTS.md"

PASS_FILL = PatternFill("solid", fgColor="C6EFCE")
FAIL_FILL = PatternFill("solid", fgColor="FFC7CE")
AUTO_NOTE = "Auto-test (pytest)"

# Map QA IDs covered by BE/tests/test_chatbot_qa.py
AUTO_PASS_IDS = {
    "PRE-03",
    "PRE-04",
    "REG-01",
    "REG-02",
    "REG-03",
    "LIST-01",
    "QA-SEL-02",
    "QA-SEL-03",
    "CMP-01",
    "CMP-08",
    "API-01",
    "API-02",
    "AUTH-01",
}


def run_pytest() -> tuple[int, str]:
    cmd = [
        str(BE_DIR / ".venv" / "Scripts" / "python.exe"),
        "-m",
        "pytest",
        "tests/test_chatbot_qa.py",
        "-q",
        "--tb=no",
    ]
    result = subprocess.run(cmd, cwd=BE_DIR, capture_output=True, text=True, encoding="utf-8")
    output = (result.stdout or "") + (result.stderr or "")
    return result.returncode, output.strip()


def update_excel(passed: bool) -> Path:
    if not XLSX.exists():
        return XLSX
    out = XLSX
    wb = load_workbook(XLSX)
    ws = wb["Test Cases"]
    result_col = 9
    note_col = 10
    today = datetime.now().strftime("%Y-%m-%d")

    for row in range(2, ws.max_row + 1):
        case_id = ws.cell(row=row, column=2).value
        if case_id not in AUTO_PASS_IDS:
            continue
        ws.cell(row=row, column=result_col, value="Pass" if passed else "Fail")
        ws.cell(row=row, column=note_col, value=AUTO_NOTE)
        ws.cell(row=row, column=12, value=today)
        fill = PASS_FILL if passed else FAIL_FILL
        for col in (result_col, note_col):
            ws.cell(row=row, column=col).fill = fill

    try:
        wb.save(out)
    except PermissionError:
        out = DOCS_DIR / "CHATBOT_QA_RESULTS.xlsx"
        wb.save(out)
    return out


def write_report(exit_code: int, pytest_output: str, smoke_output: str = "") -> None:
    status = "PASS" if exit_code == 0 else "FAIL"
    lines = [
        "# Chatbot QA — Kết quả chạy tự động",
        "",
        f"- **Thời gian:** {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"- **Pytest:** {status}",
        f"- **Test file:** `BE/tests/test_chatbot_qa.py`",
        "",
        "## Pytest output",
        "",
        "```",
        pytest_output or "(no output)",
        "```",
    ]
    if smoke_output:
        lines.extend(["", "## Live smoke (API + Gmail + OpenRouter)", "", smoke_output])
    lines.extend(
        [
            "",
            "## Test case tự động (pytest → Excel)",
            "",
        ]
    )
    for case_id in sorted(AUTO_PASS_IDS):
        lines.append(f"- {case_id}")
    lines.extend(
        [
            "",
            "## Live smoke (8 bước → sheet Smoke Test + Excel)",
            "",
            "Chạy: `BE\\.venv\\Scripts\\python.exe docs\\run_chatbot_smoke_live.py`",
            "",
            "- PRE-05, PRE-06, LIST-01, LIST-04",
            "- QA-SEL-01, REG-01, CMP-01",
            "",
            "Chi tiết: `docs/CHATBOT_SMOKE_LIVE.md`",
        ]
    )
    REPORT.write_text("\n".join(lines), encoding="utf-8")


def run_smoke_live() -> tuple[int, str]:
    cmd = [str(BE_DIR / ".venv" / "Scripts" / "python.exe"), str(DOCS_DIR / "run_chatbot_smoke_live.py")]
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    smoke_md = DOCS_DIR / "CHATBOT_SMOKE_LIVE.md"
    snippet = smoke_md.read_text(encoding="utf-8") if smoke_md.exists() else result.stdout
    return result.returncode, snippet.strip()


def main() -> int:
    exit_code, output = run_pytest()
    saved_xlsx = update_excel(exit_code == 0)

    smoke_code, smoke_text = run_smoke_live()
    write_report(exit_code, output, smoke_text)

    print(output)
    print(f"\nPytest Excel: {saved_xlsx}")
    print(f"Smoke: {'PASS' if smoke_code == 0 else 'FAIL'} — see docs/CHATBOT_SMOKE_LIVE.md")
    return exit_code or smoke_code


if __name__ == "__main__":
    raise SystemExit(main())
