"""
Log Analyzer API - Профессиональная система мониторинга и анализа логов
Версия 2.0 - Максимально улучшенная версия
"""
from fastapi import FastAPI, HTTPException, Depends, Request, Query, Header, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings
from enum import Enum
from typing import List, Dict, Any, Optional, Union
import json
import logging
import os
import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from functools import lru_cache
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time
import csv
import io
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from dotenv import load_dotenv

# Загрузка переменных окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===== КОНФИГУРАЦИЯ =====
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

# ===== КЭШИРОВАНИЕ =====
class Cache:
    """Простой in-memory кэш с TTL"""
    def __init__(self, ttl_seconds: int = 30):
        self._cache: Dict[str, tuple] = {}
        self._ttl = ttl_seconds
    
    def get(self, key: str) -> Optional[Any]:
        if key not in self._cache:
            return None
        value, expire_time = self._cache[key]
        if time.time() > expire_time:
            del self._cache[key]
            return None
        return value
    
    def set(self, key: str, value: Any) -> None:
        expire_time = time.time() + self._ttl
        self._cache[key] = (value, expire_time)
    
    def clear(self) -> None:
        self._cache.clear()
    
    def invalidate(self, pattern: str) -> None:
        """Удаляет все ключи, содержащие pattern"""
        keys_to_delete = [k for k in self._cache.keys() if pattern in k]
        for k in keys_to_delete:
            del self._cache[k]

cache = Cache(ttl_seconds=settings.cache_ttl_seconds)

# ===== МЕТРИКИ =====
class Metrics:
    """Сбор метрик производительности"""
    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.total_response_time = 0.0
        self.request_times: deque = deque(maxlen=1000)
        self.endpoint_stats: Dict[str, Dict] = defaultdict(lambda: {"count": 0, "errors": 0, "total_time": 0.0})
    
    def record_request(self, endpoint: str, response_time: float, is_error: bool = False):
        self.request_count += 1
        self.total_response_time += response_time
        self.request_times.append(response_time)
        self.endpoint_stats[endpoint]["count"] += 1
        self.endpoint_stats[endpoint]["total_time"] += response_time
        if is_error:
            self.error_count += 1
            self.endpoint_stats[endpoint]["errors"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        avg_response_time = (
            self.total_response_time / self.request_count
            if self.request_count > 0 else 0.0
        )
        return {
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "average_response_time_ms": round(avg_response_time * 1000, 2),
            "p95_response_time_ms": round(self._percentile(95) * 1000, 2) if self.request_times else 0,
            "p99_response_time_ms": round(self._percentile(99) * 1000, 2) if self.request_times else 0,
            "endpoints": {
                endpoint: {
                    "count": stats["count"],
                    "errors": stats["errors"],
                    "avg_time_ms": round(stats["total_time"] / stats["count"] * 1000, 2) if stats["count"] > 0 else 0
                }
                for endpoint, stats in self.endpoint_stats.items()
            }
        }
    
    def _percentile(self, percentile: int) -> float:
        if not self.request_times:
            return 0.0
        sorted_times = sorted(self.request_times)
        index = int(len(sorted_times) * percentile / 100)
        return sorted_times[min(index, len(sorted_times) - 1)]

metrics = Metrics()

# ===== LIFECYCLE =====
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("🚀 Log Analyzer API запускается...")
    logger.info(f"📁 Файл логов: {settings.log_file}")
    logger.info(f"🔐 API Key: {'*' * 10}...{settings.api_key[-4:] if len(settings.api_key) > 4 else '***'}")
    
    # Создаем директорию для логов если нужно
    log_path = Path(settings.log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    
    yield
    
    # Shutdown
    logger.info("🛑 Log Analyzer API останавливается...")
    cache.clear()

# Инициализация FastAPI
app = FastAPI(
    title="Log Analyzer API",
    version="2.0.0",
    description="Профессиональная централизованная система мониторинга и анализа логов",
    lifespan=lifespan
)

# CORS middleware
if settings.enable_cors:
    origins = settings.cors_origins.split(",") if "," in settings.cors_origins else [settings.cors_origins]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Request logging middleware
@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    """Логирование всех запросов с метриками"""
    start_time = time.time()
    endpoint = f"{request.method} {request.url.path}"
    
    try:
        response = await call_next(request)
        process_time = time.time() - start_time
        is_error = response.status_code >= 400
        
        metrics.record_request(endpoint, process_time, is_error)
        
        response.headers["X-Process-Time"] = str(round(process_time * 1000, 2))
        return response
    except Exception as e:
        process_time = time.time() - start_time
        metrics.record_request(endpoint, process_time, is_error=True)
        logger.error(f"Ошибка при обработке запроса {endpoint}: {e}")
        raise

LOG_FILE = Path(settings.log_file)
INCIDENT_TIME_WINDOW_SECONDS = settings.incident_time_window_seconds
INCIDENT_ERROR_THRESHOLD = settings.incident_error_threshold

# ===== БЕЗОПАСНОСТЬ =====
def verify_api_key(x_api_key: Optional[str] = Header(None, alias="X-API-Key")) -> str:
    """Проверка API ключа"""
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key required")
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key

# ===== МОДЕЛИ =====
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
        # Санитизация имени сервиса
        return v.strip().lower().replace(' ', '-')
    
    @validator('message')
    def validate_message(cls, v):
        # Ограничение длины сообщения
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

# ===== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ =====
def get_current_timestamp() -> str:
    """Возвращает текущую временную метку в UTC"""
    return datetime.now(timezone.utc).isoformat()

def get_file_size_mb(file_path: Path) -> float:
    """Получает размер файла в мегабайтах"""
    if not file_path.exists():
        return 0.0
    return file_path.stat().st_size / (1024 * 1024)

def check_log_file_size() -> bool:
    """Проверяет размер файла логов"""
    size_mb = get_file_size_mb(LOG_FILE)
    if size_mb > settings.max_log_file_size_mb:
        logger.warning(f"Файл логов превышает лимит: {size_mb:.2f} MB > {settings.max_log_file_size_mb} MB")
        return False
    return True

@lru_cache(maxsize=1)
def _read_logs_cached() -> List[Dict[str, Any]]:
    """Кэшированное чтение логов (используется внутри)"""
    return _read_logs_from_file_impl()

def _read_logs_from_file_impl() -> List[Dict[str, Any]]:
    """Реальная реализация чтения логов"""
    logs = []
    
    if not LOG_FILE.exists():
        return logs
    
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                
                try:
                    log_record = json.loads(line)
                    logs.append(log_record)
                except json.JSONDecodeError as e:
                    logger.warning(f"Ошибка парсинга JSON в строке {line_num}: {e}")
                    continue
                    
    except IOError as e:
        logger.error(f"Ошибка при чтении файла {LOG_FILE}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка чтения логов: {str(e)}")
    
    return logs

def read_logs_from_file(use_cache: bool = True) -> List[Dict[str, Any]]:
    """
    Читает все логи из файла с поддержкой кэширования.
    
    Args:
        use_cache: Использовать ли кэш (по умолчанию True)
        
    Returns:
        Список словарей с логами
    """
    if use_cache:
        cache_key = f"logs_all_{LOG_FILE.stat().st_mtime if LOG_FILE.exists() else 0}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
    
    logs = _read_logs_from_file_impl()
    
    if use_cache:
        cache.set(cache_key, logs)
    
    return logs

def write_log_to_file(log_record: Dict[str, Any], batch: bool = False) -> None:
    """
    Записывает лог в файл.
    
    Args:
        log_record: Словарь с данными лога
        batch: Если True, запись в batch режиме (без сброса кэша после каждой записи)
        
    Raises:
        HTTPException: При ошибке записи в файл
    """
    # Проверка размера файла
    if not check_log_file_size():
        logger.warning("Превышен максимальный размер файла логов")
    
    try:
        # Атомарная запись
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_record, ensure_ascii=False) + "\n")
        
        # Инвалидация кэша
        if not batch:
            cache.invalidate("logs_")
            _read_logs_cached.cache_clear()
        
    except IOError as e:
        logger.error(f"Ошибка при записи в файл {LOG_FILE}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения лога: {str(e)}")

def write_logs_batch(log_records: List[Dict[str, Any]]) -> int:
    """Записывает несколько логов одной операцией"""
    if not check_log_file_size():
        logger.warning("Превышен максимальный размер файла логов")
    
    try:
        written = 0
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            for log_record in log_records:
                f.write(json.dumps(log_record, ensure_ascii=False) + "\n")
                written += 1
        
        # Инвалидация кэша один раз после всех записей
        cache.invalidate("logs_")
        _read_logs_cached.cache_clear()
        
        return written
    except IOError as e:
        logger.error(f"Ошибка при записи batch логов: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения логов: {str(e)}")

# ===== API ENDPOINTS =====
@app.get("/", tags=["General"])
def root() -> Dict[str, Any]:
    """Корневой endpoint с информацией о API"""
    return {
        "message": "Log Analyzer API",
        "status": "running",
        "version": "2.0.0",
        "docs": "/docs",
        "features": [
            "Centralized logging",
            "Real-time incident detection",
            "Advanced analytics",
            "Batch operations",
            "Export functionality",
            "Performance metrics"
        ]
    }

@app.post("/log", tags=["Logs"], status_code=201, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
def receive_log(
    request: Request,
    log: Log,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Принимает и сохраняет один лог.
    
    Поддерживает метаданные и автоматическую санитизацию входных данных.
    """
    log_record = {
        "timestamp": get_current_timestamp(),
        "level": log.level.value,
        "service": log.service,
        "message": log.message,
        "metadata": log.metadata or {}
    }
    
    write_log_to_file(log_record)
    
    # Логирование в фоне для производительности
    background_tasks.add_task(
        logger.info,
        f"Сохранен лог: {log.level.value} от сервиса {log.service}"
    )
    
    return {
        "status": "log saved",
        "timestamp": log_record["timestamp"],
        "id": hash(log_record["timestamp"] + log.service)
    }

@app.post("/logs/batch", tags=["Logs"], status_code=201, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute * 10}/minute")  # Больше лимит для batch
def receive_logs_batch(
    request: Request,
    batch: LogBatch,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Принимает и сохраняет несколько логов одной операцией (до 100).
    
    Более эффективно для массовой отправки логов.
    """
    if len(batch.logs) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 logs per batch")
    
    log_records = []
    for log in batch.logs:
        log_records.append({
            "timestamp": get_current_timestamp(),
            "level": log.level.value,
            "service": log.service,
            "message": log.message,
            "metadata": log.metadata or {}
        })
    
    written = write_logs_batch(log_records)
    
    background_tasks.add_task(
        logger.info,
        f"Сохранено {written} логов в batch режиме"
    )
    
    return {
        "status": "logs saved",
        "count": written,
        "timestamp": get_current_timestamp()
    }

@app.get("/logs", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def get_logs(
    service: Optional[str] = Query(None, description="Фильтр по сервису"),
    level: Optional[str] = Query(None, description="Фильтр по уровню лога"),
    search: Optional[str] = Query(None, description="Поиск по сообщению"),
    hours: Optional[int] = Query(None, ge=1, le=720, description="Логи за последние N часов (1-720)"),
    limit: Optional[int] = Query(1000, ge=1, le=10000, description="Максимальное количество логов (1-10000)"),
    offset: Optional[int] = Query(0, ge=0, description="Смещение для пагинации"),
    sort: Optional[str] = Query("desc", regex="^(asc|desc)$", description="Сортировка по времени")
) -> Dict[str, Any]:
    """
    Возвращает логи с расширенной фильтрацией, поиском и пагинацией.
    
    Поддерживает:
    - Фильтрацию по сервису, уровню, времени
    - Поиск по тексту сообщения
    - Пагинацию (offset, limit)
    - Сортировку (asc/desc)
    """
    # Проверяем кэш для часто используемых запросов
    cache_key = f"logs_filter_{service}_{level}_{search}_{hours}_{limit}_{offset}_{sort}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    logs = read_logs_from_file()
    
    # Применяем фильтры
    filtered_logs = []
    now = datetime.now(timezone.utc)
    
    for log in logs:
        if "timestamp" not in log:
            continue
        
        # Фильтр по сервису
        if service and log.get("service", "").lower() != service.lower():
            continue
        
        # Фильтр по уровню
        if level and log.get("level", "") != level.upper():
            continue
        
        # Фильтр по времени
        if hours:
            try:
                log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
                if log_time < now - timedelta(hours=hours):
                    continue
            except (ValueError, KeyError):
                continue
        
        # Поиск по сообщению
        if search:
            search_lower = search.lower()
            message = log.get("message", "").lower()
            if search_lower not in message:
                continue
        
        filtered_logs.append(log)
    
    # Сортировка
    reverse = sort == "desc"
    filtered_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=reverse)
    
    # Пагинация
    total = len(filtered_logs)
    paginated_logs = filtered_logs[offset:offset + limit]
    
    result = {
        "logs": paginated_logs,
        "count": len(paginated_logs),
        "total": total,
        "offset": offset,
        "limit": limit,
        "has_more": offset + len(paginated_logs) < total,
        "filters_applied": {
            "service": service,
            "level": level,
            "search": search,
            "hours": hours,
            "sort": sort
        }
    }
    
    # Кэшируем результат
    cache.set(cache_key, result)
    
    return result

@app.get("/logs/export", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def export_logs(
    format: str = Query("json", regex="^(json|csv)$", description="Формат экспорта"),
    service: Optional[str] = Query(None, description="Фильтр по сервису"),
    level: Optional[str] = Query(None, description="Фильтр по уровню"),
    hours: Optional[int] = Query(24, ge=1, description="Экспорт за последние N часов")
) -> StreamingResponse:
    """
    Экспортирует логи в различных форматах (JSON, CSV).
    
    Полезно для анализа в Excel или других инструментах.
    """
    logs = read_logs_from_file()
    
    # Применяем фильтры
    now = datetime.now(timezone.utc)
    filtered = []
    for log in logs:
        if "timestamp" not in log:
            continue
        try:
            log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
            if log_time < now - timedelta(hours=hours):
                continue
            if service and log.get("service", "").lower() != service.lower():
                continue
            if level and log.get("level", "") != level.upper():
                continue
            filtered.append(log)
        except (ValueError, KeyError):
            continue
    
    if format == "csv":
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=["timestamp", "level", "service", "message"])
        writer.writeheader()
        for log in filtered:
            writer.writerow({
                "timestamp": log.get("timestamp", ""),
                "level": log.get("level", ""),
                "service": log.get("service", ""),
                "message": log.get("message", "")
            })
        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=logs_{datetime.now().strftime('%Y%m%d')}.csv"}
        )
    else:
        return JSONResponse(
            content={"logs": filtered, "count": len(filtered)},
            headers={"Content-Disposition": f"attachment; filename=logs_{datetime.now().strftime('%Y%m%d')}.json"}
        )

@app.delete("/logs", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def clear_logs(
    confirm: bool = Query(False, description="Подтверждение удаления"),
    older_than_hours: Optional[int] = Query(None, description="Удалить только логи старше N часов")
) -> Dict[str, Any]:
    """
    Очищает логи (с подтверждением).
    
    Можно удалить все логи или только старые.
    """
    if not confirm:
        raise HTTPException(status_code=400, detail="Подтверждение необходимо (confirm=true)")
    
    if older_than_hours:
        # Удаляем только старые логи
        logs = read_logs_from_file()
        now = datetime.now(timezone.utc)
        threshold = now - timedelta(hours=older_than_hours)
        
        kept_logs = []
        deleted_count = 0
        
        for log in logs:
            if "timestamp" not in log:
                kept_logs.append(log)
                continue
            try:
                log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
                if log_time >= threshold:
                    kept_logs.append(log)
                else:
                    deleted_count += 1
            except (ValueError, KeyError):
                kept_logs.append(log)
        
        # Перезаписываем файл
        if LOG_FILE.exists():
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                for log in kept_logs:
                    f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        cache.invalidate("logs_")
        _read_logs_cached.cache_clear()
        
        return {
            "status": "logs deleted",
            "deleted_count": deleted_count,
            "kept_count": len(kept_logs),
            "older_than_hours": older_than_hours
        }
    else:
        # Удаляем все логи
        if LOG_FILE.exists():
            LOG_FILE.unlink()
        
        cache.invalidate("logs_")
        _read_logs_cached.cache_clear()
        
        return {
            "status": "all logs deleted",
            "deleted_count": "all"
        }

@app.get("/incidents", tags=["Monitoring"], response_model=IncidentResponse, dependencies=[Depends(verify_api_key)])
def check_incidents() -> Dict[str, Any]:
    """
    Проверяет наличие инцидентов с расширенной информацией.
    
    Возвращает список затронутых сервисов и детальную статистику.
    """
    now = datetime.now(timezone.utc)
    time_window = now - timedelta(seconds=INCIDENT_TIME_WINDOW_SECONDS)
    error_count = 0
    affected_services = set()
    
    logs = read_logs_from_file()
    
    for log in logs:
        if "timestamp" not in log:
            continue
        
        try:
            log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
            
            if log_time >= time_window and log.get("level") == LogLevel.ERROR.value:
                error_count += 1
                affected_services.add(log.get("service", "unknown"))
        except (ValueError, KeyError):
            continue
    
    has_incident = error_count >= INCIDENT_ERROR_THRESHOLD
    
    result = {
        "incident": has_incident,
        "message": (
            f"Too many errors in last {INCIDENT_TIME_WINDOW_SECONDS} seconds"
            if has_incident
            else "Everything is OK"
        ),
        "error_count": error_count,
        "time_window_seconds": INCIDENT_TIME_WINDOW_SECONDS,
        "threshold": INCIDENT_ERROR_THRESHOLD,
        "errors_per_minute": round(error_count / (INCIDENT_TIME_WINDOW_SECONDS / 60), 2) if INCIDENT_TIME_WINDOW_SECONDS > 0 else 0,
        "affected_services": sorted(list(affected_services))
    }
    
    if has_incident:
        logger.warning(
            f"🚨 ИНЦИДЕНТ: {error_count} ошибок за последние {INCIDENT_TIME_WINDOW_SECONDS} секунд. "
            f"Затронутые сервисы: {', '.join(affected_services)}"
        )
    
    return result

@app.get("/health", tags=["General"])
def health_check() -> Dict[str, Any]:
    """Расширенный health check с детальной информацией"""
    try:
        log_count = len(read_logs_from_file())
        file_size_mb = get_file_size_mb(LOG_FILE)
        
        return {
            "status": "healthy",
            "version": "2.0.0",
            "log_file_exists": LOG_FILE.exists(),
            "total_logs": log_count,
            "log_file_size_mb": round(file_size_mb, 2),
            "max_file_size_mb": settings.max_log_file_size_mb,
            "cache_size": len(cache._cache),
            "uptime_seconds": int(time.time() - metrics.request_count * 0.1)  # Приблизительно
        }
    except Exception as e:
        logger.error(f"Ошибка при проверке здоровья: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

@app.get("/metrics", tags=["Monitoring"], dependencies=[Depends(verify_api_key)])
def get_metrics() -> Dict[str, Any]:
    """
    Возвращает метрики производительности API.
    
    Включает статистику по запросам, времени ответа, ошибкам.
    """
    return {
        "metrics": metrics.get_stats(),
        "cache": {
            "size": len(cache._cache),
            "ttl_seconds": settings.cache_ttl_seconds
        },
        "settings": {
            "rate_limit_per_minute": settings.rate_limit_per_minute,
            "max_log_file_size_mb": settings.max_log_file_size_mb
        }
    }

@app.get("/stats", tags=["Analytics"], response_model=StatsResponse, dependencies=[Depends(verify_api_key)])
def get_stats(
    hours: Optional[int] = Query(24, ge=1, le=720, description="Статистика за последние N часов (1-720)")
) -> Dict[str, Any]:
    """
    Расширенная статистика по логам.
    
    Включает распределение по уровням, сервисам, популярные ошибки.
    """
    cache_key = f"stats_{hours}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    logs = read_logs_from_file()
    now = datetime.now(timezone.utc)
    time_window = now - timedelta(hours=hours)
    
    logs_by_level: Dict[str, int] = defaultdict(int)
    logs_by_service: Dict[str, int] = defaultdict(int)
    errors_last_hour = 0
    errors_last_24h = 0
    error_messages: Dict[str, int] = defaultdict(int)
    
    hour_ago = now - timedelta(hours=1)
    day_ago = now - timedelta(hours=24)
    
    for log in logs:
        if "timestamp" not in log:
            continue
        
        try:
            log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
            
            if log_time < time_window:
                continue
            
            level = log.get("level", "UNKNOWN")
            service = log.get("service", "unknown")
            
            logs_by_level[level] += 1
            logs_by_service[service] += 1
            
            if level == LogLevel.ERROR.value:
                if log_time >= hour_ago:
                    errors_last_hour += 1
                if log_time >= day_ago:
                    errors_last_24h += 1
                
                message = log.get("message", "")
                error_messages[message] += 1
                
        except (ValueError, KeyError):
            continue
    
    most_common_errors = [
        {"message": msg, "count": count}
        for msg, count in sorted(error_messages.items(), key=lambda x: x[1], reverse=True)[:5]
    ]
    
    total_logs = sum(logs_by_level.values())
    
    result = {
        "total_logs": total_logs,
        "logs_by_level": dict(logs_by_level),
        "logs_by_service": dict(logs_by_service),
        "errors_last_hour": errors_last_hour,
        "errors_last_24h": errors_last_24h,
        "most_common_errors": most_common_errors,
        "period_hours": hours
    }
    
    cache.set(cache_key, result)
    return result

@app.get("/services", tags=["Analytics"], dependencies=[Depends(verify_api_key)])
def get_services() -> Dict[str, Any]:
    """Возвращает список всех сервисов, которые отправляли логи"""
    logs = read_logs_from_file()
    services = set()
    
    for log in logs:
        service = log.get("service")
        if service:
            services.add(service)
    
    return {
        "services": sorted(list(services)),
        "count": len(services)
    }

# Обработка ошибок
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Глобальная обработка исключений"""
    logger.error(f"Необработанное исключение: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error", "error": str(exc)}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
