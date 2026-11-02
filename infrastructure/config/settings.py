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
    # Local-only Tool playground (POST /dev/tools/execute). Forced off in production/staging.
    enable_dev_tool_playground: bool = False

    def is_dev_tool_playground_enabled(self) -> bool:
        env = self.app_env.strip().lower()
        if env in {"production", "prod", "staging"}:
            return False
        if self.enable_dev_tool_playground:
            return True
        return env in {"development", "local", "dev"} or self.debug

    database_url: str = (
        "postgresql+psycopg://workos:workos@localhost:5433/workos"
    )
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: str = "dev-change-me-workos-jwt-secret"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    object_storage_endpoint: str = "http://localhost:9000"
    object_storage_access_key: str = "minioadmin"
    object_storage_secret_key: str = "minioadmin"
    object_storage_bucket: str = "workos"

    llm_api_key: str = ""

    # DeepSeek OpenAI-compatible Chat Completions（客服起草等真实 LLM）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"
    # Optional flat USD / 1M tokens override (both >0 disables peak/cache table).
    deepseek_price_input_per_1m: float = 0.0
    deepseek_price_output_per_1m: float = 0.0

    # SiliconFlow embeddings（知识库真实向量；无 Key 时回退 mock_embed）
    siliconflow_api_key: str = ""
    siliconflow_base_url: str = "https://api.siliconflow.cn/v1"
    siliconflow_embedding_model: str = "Qwen/Qwen3-VL-Embedding-8B"

    dify_base_url: str = ""
    dify_api_key: str = ""
    coze_base_url: str = ""
    coze_api_key: str = ""
    n8n_base_url: str = ""
    n8n_api_key: str = ""

    langfuse_host: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""

    # web_search: duckduckgo (default, no key) | tavily (needs tavily_api_key)
    web_search_provider: str = "duckduckgo"
    tavily_api_key: str = ""

    cors_origins: str = "http://localhost:3000"


@lru_cache
def get_settings() -> Settings:
    return Settings()
