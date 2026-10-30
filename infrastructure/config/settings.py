from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Enterprise AI WorkOS"
    app_env: str = "development"
    api_prefix: str = "/api/v1"
    debug: bool = True

    database_url: str = (
        "postgresql+psycopg://workos:workos@localhost:5432/workos"
    )
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "dev-change-me-workos-jwt-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    object_storage_endpoint: str = "http://localhost:9000"
    object_storage_access_key: str = "minioadmin"
    object_storage_secret_key: str = "minioadmin"
    object_storage_bucket: str = "workos"

    llm_api_key: str = ""

    dify_base_url: str = ""
    dify_api_key: str = ""
    coze_base_url: str = ""
    coze_api_key: str = ""
    n8n_base_url: str = ""
    n8n_api_key: str = ""

    langfuse_host: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""

    cors_origins: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
