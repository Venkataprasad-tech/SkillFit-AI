from functools import lru_cache

from pydantic import AliasChoices, Field
from pydantic_settings import (
    BaseSettings,
    SettingsConfigDict,
)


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

    frontend_url: str = (
        "http://localhost:5173"
    )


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
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()