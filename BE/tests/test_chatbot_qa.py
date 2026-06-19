"""Automated chatbot QA tests (backend + API smoke)."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from src.config.settings import settings
from src.main import create_app
from src.services.chat_calendar_service import is_calendar_intent
from src.services.chat_compose_service import _apply_reply_defaults, is_compose_intent
from src.services.chat_service import (
    _fallback_answer,
    _focused_metadata_answer,
    _strip_reply_quote,
    build_today_brief_reply,
    build_urgent_week_brief_reply,
    is_llm_configured,
    is_today_brief_intent,
    is_urgent_week_brief_intent,
    is_week_list_intent,
)
from src.services.openrouter_service import generate_text_with_fallback
from src.utils.date_utils import VN_TZ


# --- Intent classification (REG-01, REG-03, CMP-08) ---

COMPOSE_CASES = [
    ("ai là người gửi mail này", False),
    ("ai la nguoi gui mail nay", False),
    ("tóm tắt mail này", False),
    ("mail này ai gửi", False),
    ("Viết mail xin nghỉ gửi giảng viên", True),
    ("soạn mail xin nghỉ", True),
    ("viết mail xác nhận ư", True),
    ("gửi mail cho thầy", True),
    ("hãy gửi mail cho thầy", True),
]

WEEK_LIST_CASES = [
    ("Cho tôi xem tất cả mail trong tuần", True),
    ("Danh sách mail tuần này", True),
    ("tóm tắt mail này", False),
]

TODAY_BRIEF_CASES = [
    ("hôm nay có thông báo gì không", True),
    ("thông báo hôm nay", True),
    ("hôm nay có mail gì", True),
    ("lịch hôm nay có gì", False),
    ("tóm tắt mail này", False),
]

URGENT_WEEK_BRIEF_CASES = [
    ("tuần này có email khẩn cấp nào không", True),
    ("Tuần này có email khẩn nào không?", True),
    ("email urgent tuần này", True),
    ("có mail khẩn nào không", True),
    ("tóm tắt mail khẩn này", False),
    ("Cho tôi xem tất cả mail trong tuần", False),
]

CALENDAR_CASES = [
    ("ghi deadline vào lịch", True),
    ("nhắc tôi thi TOEIC", True),
    ("thêm vào calendar", True),
    ("tóm tắt mail này", False),
    ("lịch hôm nay có gì", False),
    ("xem lịch tuần này", False),
]


@pytest.mark.parametrize("text,expected", COMPOSE_CASES)
def test_compose_intent_classification(text: str, expected: bool) -> None:
    assert is_compose_intent(text) is expected


@pytest.mark.parametrize("text,expected", WEEK_LIST_CASES)
def test_week_list_intent_classification(text: str, expected: bool) -> None:
    assert is_week_list_intent(text) is expected


@pytest.mark.parametrize("text,expected", TODAY_BRIEF_CASES)
def test_today_brief_intent_classification(text: str, expected: bool) -> None:
    assert is_today_brief_intent(text) is expected


@pytest.mark.parametrize("text,expected", URGENT_WEEK_BRIEF_CASES)
def test_urgent_week_brief_intent_classification(text: str, expected: bool) -> None:
    assert is_urgent_week_brief_intent(text) is expected


@patch("src.services.chat_service._list_session_emails")
def test_today_brief_reply_groups_by_label(mock_list_emails) -> None:
    mock_list_emails.return_value = [
        {
            "imap_id": "1",
            "subject": "Urgent tuition",
            "label": "Urgent",
            "time": "Thu, 19 Jun 2026 08:00:00 +0700",
            "sender_name": "Finance",
            "sender_email": "finance@vku.udn.vn",
        },
        {
            "imap_id": "2",
            "subject": "Info survey",
            "label": "Info",
            "time": "Thu, 19 Jun 2026 09:30:00 +0700",
            "sender_name": "CTSV",
            "sender_email": "ctsv@vku.udn.vn",
        },
        {
            "imap_id": "3",
            "subject": "Yesterday mail",
            "label": "Info",
            "time": "Wed, 18 Jun 2026 09:30:00 +0700",
            "sender_name": "Old",
            "sender_email": "old@vku.udn.vn",
        },
    ]

    with patch("src.services.chat_service.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2026, 6, 19, 10, 0, tzinfo=VN_TZ)
        answer, pickable, mode = build_today_brief_reply("token")

    assert mode == "list"
    assert len(pickable) == 2
    assert "Urgent tuition" in answer
    assert "Info survey" in answer
    assert "Yesterday mail" not in answer
    assert "Khẩn / Urgent" in answer
    assert "Thông tin / Info" in answer


@patch("src.services.chat_service._list_session_emails")
def test_urgent_week_brief_reply_lists_only_urgent(mock_list_emails) -> None:
    mock_list_emails.return_value = [
        {
            "imap_id": "1",
            "subject": "Urgent tuition",
            "label": "Urgent",
            "time": "Thu, 19 Jun 2026 08:00:00 +0700",
            "sender_name": "Finance",
            "sender_email": "finance@vku.udn.vn",
        },
        {
            "imap_id": "2",
            "subject": "Info survey",
            "label": "Info",
            "time": "Thu, 19 Jun 2026 09:30:00 +0700",
            "sender_name": "CTSV",
            "sender_email": "ctsv@vku.udn.vn",
        },
        {
            "imap_id": "3",
            "subject": "Old urgent",
            "label": "Urgent",
            "time": "Wed, 10 Jun 2026 09:30:00 +0700",
            "sender_name": "Old",
            "sender_email": "old@vku.udn.vn",
        },
    ]

    with patch("src.services.chat_service.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2026, 6, 19, 10, 0, tzinfo=timezone.utc)
        answer, pickable, mode = build_urgent_week_brief_reply("token")

    assert mode == "list"
    assert len(pickable) == 1
    assert pickable[0]["imap_id"] == "1"
    assert "Urgent tuition" in answer
    assert "Info survey" not in answer
    assert "Old urgent" not in answer
    assert "email khẩn (Urgent)" in answer


@pytest.mark.parametrize("text,expected", CALENDAR_CASES)
def test_calendar_intent_classification(text: str, expected: bool) -> None:
    assert is_calendar_intent(text) is expected


# --- Metadata fallback (QA-SEL-02, API-04 partial) ---

SAMPLE_CTX = {
    "subject": "Thông báo TOEIC",
    "sender_name": "Trung tâm Ngoại ngữ Tin học VKU",
    "sender_email": "flic@vku.udn.vn",
    "body": "Thông báo đăng ký thi TOEIC tháng 07/2026.",
    "deadline": ["18/07/2026"],
    "label": "Urgent",
    "time": "Thu, 11 Jun 2026",
}


def test_focused_sender_answer() -> None:
    answer = _focused_metadata_answer("ai là người gửi mail này", SAMPLE_CTX)
    assert answer is not None
    assert "Trung tâm Ngoại ngữ Tin học VKU" in answer
    assert "flic@vku.udn.vn" in answer


def test_focused_summary_fallback() -> None:
    answer = _fallback_answer("tóm tắt mail này", [SAMPLE_CTX])
    assert "Tóm tắt email" in answer
    assert "TOEIC" in answer
    assert "OpenRouter" not in answer or "chế độ tóm tắt" not in answer


def test_compose_intent_does_not_trigger_on_sender_question() -> None:
    assert is_compose_intent("ai là người gửi mail này") is False


def test_reply_quote_does_not_trigger_today_brief_on_compose() -> None:
    quoted = (
        '[Trả lời: "Hôm nay (19/06/2026) có 1 email trong hộp thư đã đồng bộ"]\n'
        "viết mail xác nhận ư"
    )
    intent = _strip_reply_quote(quoted)
    assert is_today_brief_intent(intent) is False
    assert is_compose_intent(intent) is True


def test_apply_reply_defaults_sets_recipient_and_subject() -> None:
    draft = {
        "to_email": "",
        "to_name": "",
        "subject": "Xác nhận thông tin sinh viên",
        "body": "Nội dung",
        "summary": "Tóm tắt",
    }
    reply_context = {
        "subject": "Fwd: Xin phép nghỉ học",
        "sender_name": "quoc bao",
        "sender_email": "bao.test@vku.udn.vn",
        "body": "Xin phép nghỉ buổi chiều",
    }
    result = _apply_reply_defaults(draft, reply_context)
    assert result["to_email"] == "bao.test@vku.udn.vn"
    assert result["to_name"] == "quoc bao"
    assert result["subject"] == "Re: Fwd: Xin phép nghỉ học"


# --- API routes (API-01, AUTH-01 partial) ---

@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


def test_chat_status_endpoint(client: TestClient) -> None:
    response = client.get("/api/chat/status")
    assert response.status_code == 200
    data = response.json()
    assert "configured" in data
    assert "model" in data
    if is_llm_configured():
        assert data["configured"] is True


def test_chat_requires_valid_session(client: TestClient) -> None:
    response = client.post(
        "/api/chat",
        json={"session_token": "invalid-token", "message": "xin chào"},
    )
    assert response.status_code == 401


def test_chat_emails_requires_valid_session(client: TestClient) -> None:
    response = client.post(
        "/api/chat/emails",
        json={"session_token": "invalid-token", "days": 7},
    )
    assert response.status_code == 401


def test_compose_draft_requires_valid_session(client: TestClient) -> None:
    response = client.post(
        "/api/chat/compose-draft",
        json={"session_token": "invalid-token", "instruction": "viết mail"},
    )
    assert response.status_code == 401


# --- OpenRouter connectivity (API-02, REG-02 partial) ---

@pytest.mark.integration
def test_openrouter_model_chain() -> None:
    if not is_llm_configured():
        pytest.skip("OPENROUTER_API_KEY not configured")
    answer = generate_text_with_fallback(
        "Trả lời đúng một từ: OK",
        settings.openrouter_api_key,
        settings.openrouter_model_candidates(),
        base_url=settings.openrouter_base_url,
    )
    assert answer.strip()


@pytest.mark.integration
def test_live_chat_status() -> None:
    try:
        response = httpx.get("http://127.0.0.1:8000/api/chat/status", timeout=10)
    except httpx.HTTPError:
        pytest.skip("Backend not running on port 8000")
    assert response.status_code == 200
    data = response.json()
    assert data.get("configured") is True
    assert "deepseek" in data.get("model", "").lower() or data.get("model")


# --- Mocked chat with focus (API-02, QA-SEL-02 logic) ---

MOCK_SESSION = {
    "session_token": "test-session",
    "email": "student@vku.udn.vn",
    "gmail_app_password": "",
}

MOCK_EMAILS = [
    {
        "imap_id": "imap-toeic-1",
        "subject": "Thông báo TOEIC",
        "label": "Urgent",
        "time": "Thu, 11 Jun 2026 10:52:44 +0700",
        "sender_name": "Trung tâm Ngoại ngữ Tin học VKU",
        "sender_email": "flic@vku.udn.vn",
        "deadline": ["18/07/2026"],
        "money": [],
        "confidence": 0.9,
    },
]


@patch("src.routes.chat.get_session_credentials", return_value=MOCK_SESSION)
@patch("src.services.chat_service._list_session_emails", return_value=MOCK_EMAILS)
@patch("src.services.chat_service.fetch_email_body", return_value="Nội dung thông báo TOEIC.")
@patch(
    "src.services.chat_service.generate_text_with_fallback",
    return_value="Người gửi là Trung tâm Ngoại ngữ Tin học VKU.",
)
def test_chat_with_focus_returns_openrouter_answer(
    _mock_gen: object,
    _mock_body: object,
    _mock_emails: object,
    _mock_session: object,
) -> None:
    client = TestClient(create_app())
    response = client.post(
        "/api/chat",
        json={
            "session_token": "test-session",
            "message": "ai là người gửi mail này",
            "focus_imap_id": "imap-toeic-1",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "openrouter"
    assert "VKU" in data["answer"] or "Trung tâm" in data["answer"]
    assert len(data["sources"]) <= 3


@patch("src.routes.chat.get_session_credentials", return_value=MOCK_SESSION)
@patch("src.services.chat_service._list_session_emails", return_value=MOCK_EMAILS)
def test_week_list_via_chat_endpoint(
    _emails_mock: object,
    _session_mock: object,
    client: TestClient,
) -> None:
    response = client.post(
        "/api/chat",
        json={
            "session_token": "test-session",
            "message": "Cho tôi xem tất cả mail trong tuần",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["mode"] == "list"
    assert len(data["pickable_emails"]) >= 1
