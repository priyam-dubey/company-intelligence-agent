from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    google_credentials_json: str = ""
    sheet_id: str = ""
    worksheet_name: str = "Sheet1"
    database_url: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash-lite"
    trigger_api_key: str = ""
    scrape_timeout_ms: int = 15000
    batch_limit: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
