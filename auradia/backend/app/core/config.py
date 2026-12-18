import base64
from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    # Both secrets come from the environment and are never stored in the database.
    master_key: str  # base64, 32 bytes
    jwt_secret: str
    token_minutes: int = 60
    llm_api_key: str = ""  # empty means templates only
    llm_model: str = "claude-haiku-5-5"
    model_path: str = "../ml/models/baseline.joblib"

    @field_validator("jwt_secret")
    @classmethod
    def long_enough(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return value

    def master_key_bytes(self) -> bytes:
        key = base64.b64decode(self.master_key)
        if len(key) != 32:
            raise ValueError("MASTER_KEY must be 32 bytes, base64 encoded")
        return key


@lru_cache
def get_settings() -> Settings:
    return Settings()
