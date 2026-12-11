from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"


class Settings(BaseSettings):

    # ======================================================
    # APPLICATION
    # ======================================================

    app_name: str = "SkillFit AI"

    app_env: str = "development"

    debug: bool = True


    # ======================================================
    # DATABASE
    # ======================================================

    database_url: str


    # ======================================================
    # JWT
    # ======================================================

    jwt_secret_key: str = Field(
        validation_alias=AliasChoices(
            "JWT_SECRET_KEY",
            "SECRET_KEY",
        )
    )

    jwt_algorithm: str = "HS256"

    access_token_expire_minutes: int = 60

    refresh_token_expire_days: int = 7


    # ======================================================
    # SESSION
    # ======================================================

    session_secret_key: str | None = None


    # ======================================================
    # FRONTEND
    # ======================================================

    frontend_url: str = "http://localhost:5173"

    # Secret needed to create additional administrators after the first one.
    # Leave unset to keep admin registration closed once an admin exists.
    admin_registration_key: str | None = None

    # Optional SMTP delivery. Result publishing still works without these
    # values, but an administrator cannot send email until SMTP is configured.
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_from_name: str = "SkillFit AI Recruitment Team"
    smtp_use_tls: bool = True


    # ======================================================
    # GROQ / LLM
    # ======================================================

    groq_api_key: str

    groq_reasoning_model: str = "openai/gpt-oss-120b"

    groq_fast_model: str = "openai/gpt-oss-20b"

    groq_stt_model: str = "whisper-large-v3-turbo"

    groq_vision_model: str = "qwen/qwen3.8-27b"
    evaluation_answer_correctness_weight: float = 0.30
    evaluation_technical_knowledge_weight: float = 0.25
    evaluation_reasoning_weight: float = 0.25
    evaluation_communication_weight: float = 0.10
    evaluation_role_alignment_weight: float = 0.10


    # ======================================================
    # GOOGLE OAUTH
    # ======================================================

    google_client_id: str

    google_client_secret: str

    google_redirect_uri: str = (
        "http://127.0.0.1:8001/"
        "api/v1/auth/candidate/google/callback"
    )


    # ======================================================
    # ENVIRONMENT CONFIG
    # ======================================================

    model_config = SettingsConfigDict(
        env_file=(_ENV_FILE, ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()