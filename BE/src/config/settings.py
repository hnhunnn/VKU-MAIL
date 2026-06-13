from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BE_ROOT = Path(__file__).resolve().parent.parent.parent
ENV_FILE = BE_ROOT / ".env"


class Settings(BaseSettings):
    app_name: str = "VKU Auto Email Backend"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_prefix: str = "/api"
    cors_origins: str = (
        "http://127.0.0.1:8001,http://localhost:8001,"
        "http://127.0.0.1:5173,http://localhost:5173,"
        "http://127.0.0.1:8080,http://localhost:8080"
    )
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://127.0.0.1:8000/api/calendar/oauth/callback"
    google_login_redirect_uri: str = "http://127.0.0.1:8000/api/calendar/oauth/callback"
    google_frontend_url: str = "http://127.0.0.1:8001"
    google_calendar_scopes: str = "https://www.googleapis.com/auth/calendar.events"
    google_login_scopes: str = (
        "https://mail.google.com/,"
        "https://www.googleapis.com/auth/userinfo.email,"
        "https://www.googleapis.com/auth/calendar.events"
    )
    database_url: str = ""
    session_encryption_key: str = ""
    openrouter_api_key: str = ""
    openrouter_model: str = "deepseek/deepseek-chat"
    openrouter_fallback_models: str = "qwen/qwen-2.5-7b-instruct"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    def openrouter_model_candidates(self) -> list[str]:
        models: list[str] = []
        for raw in (self.openrouter_model, self.openrouter_fallback_models):
            for item in raw.split(","):
                model = item.strip()
                if model and model not in models:
                    models.append(model)
        return models

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


settings = Settings()
