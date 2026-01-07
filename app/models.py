"""Модели данных"""
from pydantic import BaseModel, Field, validator
from enum import Enum
from typing import List, Dict, Any, Optional


class LogLevel(str, Enum):
    """Поддерживаемые уровни логов"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class Log(BaseModel):
    """Модель лога для приема данных"""
    level: LogLevel = Field(..., description="Уровень лога")
    service: str = Field(..., min_length=1, max_length=100, description="Название сервиса")
    message: str = Field(..., min_length=1, max_length=10000, description="Текст сообщения")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Дополнительные метаданные")
    
    @validator('service')
    def validate_service(cls, v):
        return v.strip().lower().replace(' ', '-')
    
    @validator('message')
    def validate_message(cls, v):
        return v.strip()[:10000]
    
    class Config:
        json_schema_extra = {
            "example": {
                "level": "ERROR",
                "service": "auth-service",
                "message": "Authentication failed",
                "metadata": {"user_id": "123", "ip": "192.168.1.1"}
            }
        }


class LogBatch(BaseModel):
    """Модель для batch операций"""
    logs: List[Log] = Field(..., min_items=1, max_items=100, description="Список логов")


class LogRecord(BaseModel):
    """Модель сохраненного лога с временной меткой"""
    timestamp: str
    level: str
    service: str
    message: str
    metadata: Optional[Dict[str, Any]] = None


class IncidentResponse(BaseModel):
    """Модель ответа о статусе инцидента"""
    incident: bool
    message: str
    error_count: int
    time_window_seconds: int
    threshold: int
    errors_per_minute: float
    affected_services: List[str]


class StatsResponse(BaseModel):
    """Модель ответа со статистикой"""
    total_logs: int
    logs_by_level: Dict[str, int]
    logs_by_service: Dict[str, int]
    errors_last_hour: int
    errors_last_24h: int
    most_common_errors: List[Dict[str, Any]]
    period_hours: int

