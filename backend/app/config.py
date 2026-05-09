import os
from pydantic_settings import BaseSettings
from pydantic import Field, SecretStr, ValidationError

class Settings(BaseSettings):
    """All required environment variables for the FastAPI backend."""
    GEMINI_API_KEY: SecretStr = Field(..., env="GEMINI_API_KEY")
    LOG_LEVEL: str = Field("INFO", env="LOG_LEVEL")
    ALLOWED_ORIGINS: str = Field("*", env="ALLOWED_ORIGINS")  # comma‑separated
    port: int = Field(..., env="PORT")


    class Config:
        case_sensitive = False
        env_file = ".env"
        env_file_encoding = "utf-8"

# Load and validate immediately – failures abort container start
try:
    settings = Settings()
except ValidationError as exc:
    raise RuntimeError(f"❌ Invalid environment configuration:\n{exc}") from exc
