from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "MartıVista API"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = True

    database_url: str
    auth_secret_key: SecretStr = Field(min_length=32)
    auth_access_token_minutes: int = Field(default=30, gt=0, le=1440)
    product_image_directory: Path = Path("uploads/urun-gorselleri")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()