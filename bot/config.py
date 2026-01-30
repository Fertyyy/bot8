from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    BOT_TOKEN: str
    SUPERADMIN_ID: int
    DATABASE_URL: Optional[str] = None # For PostgreSQL on Render
    
    # Render Webhook Settings
    WEBHOOK_HOST: Optional[str] = None
    WEBHOOK_PATH: str = "/webhook"
    PORT: int = 10000

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

settings = Settings()
