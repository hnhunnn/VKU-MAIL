# Chatbot QA — Kết quả chạy tự động

- **Thời gian:** 2026-06-13 14:08
- **Trạng thái:** PASS
- **Test file:** `BE/tests/test_chatbot_qa.py`

## Pytest output

```
......................                                                   [100%]
============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  D:\NCKH_DATA\vku-auto-email\BE\.venv\Lib\site-packages\fastapi\testclient.py:1: StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated; install `httpx2` instead.
    from starlette.testclient import TestClient as TestClient  # noqa

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
22 passed, 1 warning in 12.45s
```

## Test case tự động hóa được (đã ghi Pass vào Excel)

- API-01
- API-02
- AUTH-01
- CMP-01
- CMP-08
- LIST-01
- PRE-03
- PRE-04
- QA-SEL-02
- QA-SEL-03
- REG-01
- REG-02
- REG-03

## Cần test thủ công trên UI

Các mục UI, Reply, Soạn mail chỉnh sửa, Gửi email, đồng bộ inbox với Gmail thật — mở `docs/CHATBOT_QA.xlsx` và test trên trình duyệt.

Smoke test nhanh:
1. Đăng nhập → Đồng bộ Inbox
2. Danh sách mail tuần → Chọn TOEIC
3. tóm tắt mail này / ai là người gửi
4. Viết mail xin nghỉ → hủy nháp