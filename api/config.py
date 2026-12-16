from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables or a .env file (e.g. MONGO_URI)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Payment Antifraud Simulator"
    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "payment_antifraud"


@lru_cache
def get_settings() -> Settings:
    return Settings()
