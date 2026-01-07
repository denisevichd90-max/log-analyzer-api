"""Конфигурация приложения"""
import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Настройки приложения из переменных окружения"""
    api_key: str = os.getenv("API_KEY", "change-me-in-production")
    rate_limit_per_minute: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "1000"))
    incident_time_window_seconds: int = int(os.getenv("INCIDENT_TIME_WINDOW_SECONDS", "60"))
    incident_error_threshold: int = int(os.getenv("INCIDENT_ERROR_THRESHOLD", "3"))
    log_file: str = os.getenv("LOG_FILE", "logs.json")
    cache_ttl_seconds: int = int(os.getenv("CACHE_TTL_SECONDS", "30"))
    max_log_file_size_mb: int = int(os.getenv("MAX_LOG_FILE_SIZE_MB", "100"))
    enable_cors: bool = os.getenv("ENABLE_CORS", "true").lower() == "true"
    cors_origins: str = os.getenv("CORS_ORIGINS", "*")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()

