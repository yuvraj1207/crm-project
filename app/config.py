from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    woocommerce_base_url: str = "https://your-store.example.com"
    woocommerce_consumer_key: str = ""
    woocommerce_consumer_secret: str = ""
    woocommerce_webhook_secret: str = "change-me"
    database_url: str = "sqlite:///./app.db"
    auth_secret: str = "dev-crm-auth-secret-change-me"
    auth_token_ttl_seconds: int = 86400
    llm_api_key: str | None = None
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"


@lru_cache
def get_settings() -> Settings:
    return Settings()