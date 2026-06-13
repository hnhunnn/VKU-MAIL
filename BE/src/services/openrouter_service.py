import json
import logging
import urllib.error
import urllib.request

logger = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"


def _is_retryable_model_error(exc: ValueError) -> bool:
    message = str(exc).lower()
    return any(
        token in message
        for token in (
            "not available in your region",
            "no endpoints found",
            "model is unavailable",
            "provider returned error",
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
    if not api_key:
        raise ValueError("OpenRouter API key is not configured.")

    url = f"{base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
        "max_tokens": 1024,
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "HTTP-Referer": "http://127.0.0.1:8001",
            "X-Title": app_name,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        logger.warning("OpenRouter API error %s: %s", exc.code, body[:500])
        detail = body
        try:
            detail = json.loads(body).get("error", {}).get("message", body)
        except json.JSONDecodeError:
            pass
        raise ValueError(f"OpenRouter API request failed: {detail}") from exc
    except urllib.error.URLError as exc:
        logger.warning("OpenRouter API unreachable: %s", exc)
        raise ValueError("OpenRouter API is unreachable.") from exc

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
    if not models:
        raise ValueError("No OpenRouter models configured.")

    last_error: ValueError | None = None
    for index, model in enumerate(models):
        try:
            return generate_text(
                prompt,
                api_key,
                model,
                base_url=base_url,
                app_name=app_name,
            )
        except ValueError as exc:
            last_error = exc
            if index < len(models) - 1 and _is_retryable_model_error(exc):
                logger.warning("OpenRouter model %s unavailable, trying fallback: %s", model, exc)
                continue
            raise

    if last_error is not None:
        raise last_error
    raise ValueError("OpenRouter returned no answer.")
