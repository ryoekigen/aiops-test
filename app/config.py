from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    mimo_api_key: SecretStr
    agent_api_token: SecretStr
    mimo_base_url: str = "https://api.xiaomimimo.com/v1"
    mimo_model: str = "mimo-v2.5-pro"
    mimo_timeout_seconds: float = Field(default=120, gt=0)
    inspection_disk_path: str = "/"
    inspection_network_host: str = "api.xiaomimimo.com"
    inspection_network_port: int = Field(default=443, ge=1, le=65535)


@lru_cache
def get_settings() -> Settings:
    return Settings()
