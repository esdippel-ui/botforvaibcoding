from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    telegram_bot_token: str
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_api_key_text: str
    default_text_model: str = "anthropic/claude-3.5-sonnet"
    openrouter_api_key_image: str
    default_image_model: str = "fal-ai/flux-pro"
    fallback_image_model: str = "openai/dall-e-3"
    log_level: str = "INFO"
    max_concurrent_tasks: int = 5
    rate_limit_rpm: int = 10
    admin_user_id: int = 0
    db_path: str = "db/vibemaster.db"


settings = Settings()
