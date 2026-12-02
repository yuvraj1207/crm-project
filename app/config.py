from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    woocommerce_base_url: str = "http://localhost:8001"
    woocommerce_webhook_secret: str = "change-me"
    database_url: str = "sqlite:///./app.db"
    llm_api_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()