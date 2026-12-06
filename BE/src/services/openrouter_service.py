"""
openrouter_service.py
=====================
GHI CHÚ TỔNG QUAN:
    Module gọi API OpenRouter – nền tảng tổng hợp nhiều mô hình LLM lớn (GPT-4, Claude, Mistral, v.v.)
    thông qua một endpoint thống nhất (giao thức tương thích OpenAI Chat Completions API).

    Cơ chế chính:
    - generate_text(): Gọi thẳng một mô hình cụ thể.
    - generate_text_with_fallback(): Thử lần lượt danh sách mô hình; nếu mô hình đầu tiên
      không khả dụng tại vùng địa lý hoặc bị lỗi provider sẽ tự động thử mô hình tiếp theo.
    - Mọi yêu cầu HTTP dùng thư viện chuẩn `urllib.request` – không phụ thuộc requests
      để tránh thêm dependency ngoài.
"""

import json
import logging
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

# GHI CHÚ: URL gốc của OpenRouter – điểm vào API Chat Completions chung cho mọi mô hình
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"


def _is_retryable_model_error(exc: ValueError) -> bool:
    # GHI CHÚ: Kiểm tra xem lỗi có phải lỗi tạm thời có thể thử lại với mô hình khác không
    # Các lỗi như "not available in your region" hay "no endpoints found" là lỗi infrastructure,
    # không phải lỗi logic → nên thử fallback mô hình khác thay vì ném luôn về client
    message = str(exc).lower()
    return any(
        token in message
        for token in (
            "not available in your region",   # Mô hình bị chặn ở khu vực hiện tại
            "no endpoints found",              # OpenRouter không tìm thấy provider chạy mô hình này
            "model is unavailable",            # Mô hình tạm thời dừng dịch vụ
            "provider returned error",         # Lỗi từ phía provider phía sau OpenRouter
        )
    )


def generate_text(
    prompt: str,
    api_key: str,
    model: str,
    *,
    base_url: str = DEFAULT_BASE_URL,
    app_name: str = "VKU Auto Email",
) -> str:
    """
    GHI CHÚ: Gọi OpenRouter Chat Completions API với một prompt đơn.

    Tham số:
        prompt    : Nội dung yêu cầu gửi đến mô hình AI (câu hỏi, lệnh soạn thảo, v.v.)
        api_key   : Khóa API OpenRouter (lấy từ biến môi trường OPENROUTER_API_KEY)
        model     : Tên mô hình OpenRouter (vd: "mistralai/mistral-7b-instruct")
        base_url  : URL gốc API, mặc định là https://openrouter.ai/api/v1
        app_name  : Tên ứng dụng gửi kèm header X-Title để OpenRouter nhận diện traffic

    Quy trình:
        1. Xây dựng payload JSON theo chuẩn OpenAI Chat Completions
        2. Thêm header Authorization Bearer {api_key}
        3. Gọi urllib.request.urlopen() với timeout 60 giây
        4. Parse JSON kết quả, trích xuất nội dung text từ choices[0].message.content
    """
    if not api_key:
        raise ValueError("OpenRouter API key is not configured.")

    # GHI CHÚ: Endpoint Chat Completions của OpenRouter
    url = f"{base_url.rstrip('/')}/chat/completions"

    # GHI CHÚ: Cấu trúc payload theo chuẩn OpenAI – role "user" với nội dung prompt
    # temperature=0.2: Câu trả lời ít sáng tạo/ngẫu nhiên → phù hợp Q&A chính xác
    # max_tokens=1024: Giới hạn độ dài phản hồi tối đa
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 1024,
    }

    # GHI CHÚ: Xây dựng đối tượng Request HTTP POST với header xác thực Bearer
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",     # Xác thực API Key với OpenRouter
            "HTTP-Referer": "http://127.0.0.1:8001",  # Referer cho biết traffic từ backend local
            "X-Title": app_name,                       # Nhận diện ứng dụng trong dashboard OpenRouter
        },
        method="POST",
    )

    try:
        # GHI CHÚ: Thực hiện gọi HTTP, timeout 60s để tránh treo tiến trình khi LLM chậm
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        # GHI CHÚ: Lỗi HTTP (4xx, 5xx) – đọc body để lấy thông báo lỗi chi tiết từ OpenRouter
        body = exc.read().decode("utf-8", errors="replace")
        logger.warning("OpenRouter API error %s: %s", exc.code, body[:500])
        detail = body
        try:
            detail = json.loads(body).get("error", {}).get("message", body)
        except json.JSONDecodeError:
            pass
        raise ValueError(f"OpenRouter API request failed: {detail}") from exc
    except urllib.error.URLError as exc:
        # GHI CHÚ: Lỗi kết nối mạng (không resolve domain, timeout...)
        logger.warning("OpenRouter API unreachable: %s", exc)
        raise ValueError("OpenRouter API is unreachable.") from exc

    # GHI CHÚ: Trích xuất nội dung text từ JSON kết quả trả về
    choices = data.get("choices") or []
    if not choices:
        raise ValueError("OpenRouter returned no answer.")

    message = choices[0].get("message") or {}
    answer = (message.get("content") or "").strip()
    if not answer:
        raise ValueError("OpenRouter returned an empty answer.")
    return answer


def generate_text_with_fallback(
    prompt: str,
    api_key: str,
    models: list[str],
    *,
    base_url: str = DEFAULT_BASE_URL,
    app_name: str = "VKU Auto Email",
) -> str:
    """
    GHI CHÚ: Gọi OpenRouter với cơ chế fallback tự động qua danh sách mô hình.

    Luồng hoạt động:
        - Thử lần lượt từng model trong danh sách `models`.
        - Nếu model hiện tại bị lỗi hạ tầng (không có endpoints, bị chặn vùng, provider lỗi)
          → tự động sang model tiếp theo.
        - Nếu lỗi khác (logic, token, v.v.) → ném lỗi ngay, không thử tiếp.
        - Nếu tất cả model đều thất bại → ném lỗi cuối cùng gặp phải.

    Ứng dụng: Hệ thống cấu hình nhiều model dự phòng trong file .env
    ví dụ: OPENROUTER_MODELS=mistralai/mistral-7b,meta-llama/llama-3-8b
    """
    if not models:
        raise ValueError("No OpenRouter models configured.")

    last_error: ValueError | None = None
    for index, model in enumerate(models):
        try:
            # GHI CHÚ: Thử gọi model hiện tại – nếu thành công trả về ngay kết quả
            return generate_text(
                prompt,
                api_key,
                model,
                base_url=base_url,
                app_name=app_name,
            )
        except ValueError as exc:
            last_error = exc
            # GHI CHÚ: Chỉ tiếp tục thử model khác khi còn model trong danh sách
            # và lỗi gặp phải là lỗi hạ tầng tạm thời (retryable)
            if index < len(models) - 1 and _is_retryable_model_error(exc):
                logger.warning("OpenRouter model %s unavailable, trying fallback: %s", model, exc)
                continue
            raise

    if last_error is not None:
        raise last_error
    raise ValueError("OpenRouter returned no answer.")
