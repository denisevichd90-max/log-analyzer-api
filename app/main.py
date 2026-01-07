"""Главный файл приложения - инициализация FastAPI"""
import logging
import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pathlib import Path

from app.config import settings
from app.cache import Cache
from app.metrics import Metrics
from app.routes import general, logs, monitoring, analytics

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация компонентов
cache = Cache(ttl_seconds=settings.cache_ttl_seconds)
metrics = Metrics()


# Lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Startup
    logger.info("🚀 Log Analyzer API запускается...")
    logger.info(f"📁 Файл логов: {settings.log_file}")
    logger.info(f"🔐 API Key: {'*' * 10}...{settings.api_key[-4:] if len(settings.api_key) > 4 else '***'}")
    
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


# Dependency функции для передачи в роутеры
def get_cache() -> Cache:
    return cache


def get_metrics() -> Metrics:
    return metrics


# Сохранение в app.state для доступа из роутеров
app.state.cache = cache
app.state.metrics = metrics

# Подключение роутеров
app.include_router(general.router)
app.include_router(logs.router)
app.include_router(monitoring.router)
app.include_router(analytics.router)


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

