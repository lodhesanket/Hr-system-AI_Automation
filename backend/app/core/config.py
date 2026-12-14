from functools import lru_cache

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file="../.env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = "development"
    app_name: str = "HRFlow API"
    api_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://hrflow:hrflow@localhost:5432/hrflow"
    jwt_secret: SecretStr = SecretStr("local-development-only-change-me-32-bytes")
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    cookie_secure: bool = False
    frontend_origin: str = "http://localhost:4200"

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env == "production" and (
            len(self.jwt_secret.get_secret_value()) < 32
            or "change-me" in self.jwt_secret.get_secret_value()
        ):
            raise ValueError("JWT_SECRET must be a unique value of at least 32 characters in production")
        if self.access_token_minutes < 1 or self.refresh_token_days < 1:
            raise ValueError("Token lifetimes must be positive")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

