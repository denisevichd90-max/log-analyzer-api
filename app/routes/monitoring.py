"""Endpoints для мониторинга"""
from fastapi import APIRouter, Depends, Request
from typing import Dict, Any
from datetime import datetime, timedelta, timezone

from app.models import IncidentResponse, LogLevel
from app.config import settings
from app.security import verify_api_key
from app.storage import read_logs_from_file
from app.cache import Cache
from app.metrics import Metrics

router = APIRouter()

INCIDENT_TIME_WINDOW_SECONDS = settings.incident_time_window_seconds
INCIDENT_ERROR_THRESHOLD = settings.incident_error_threshold


def get_cache(request: Request) -> Cache:
    return request.app.state.cache


def get_metrics_instance(request: Request) -> Metrics:
    return request.app.state.metrics


@router.get("/incidents", tags=["Monitoring"], response_model=IncidentResponse, dependencies=[Depends(verify_api_key)])
def check_incidents(cache: Cache = Depends(get_cache)) -> Dict[str, Any]:
    """Проверяет наличие инцидентов с расширенной информацией"""
    now = datetime.now(timezone.utc)
    time_window = now - timedelta(seconds=INCIDENT_TIME_WINDOW_SECONDS)
    error_count = 0
    affected_services = set()
    
    logs = read_logs_from_file(cache=cache)
    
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
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(
            f"🚨 ИНЦИДЕНТ: {error_count} ошибок за последние {INCIDENT_TIME_WINDOW_SECONDS} секунд. "
            f"Затронутые сервисы: {', '.join(affected_services)}"
        )
    
    return result


@router.get("/metrics", tags=["Monitoring"], dependencies=[Depends(verify_api_key)])
def get_metrics(metrics: Metrics = Depends(get_metrics_instance)) -> Dict[str, Any]:
    """Возвращает метрики производительности API"""
    return {
        "metrics": metrics.get_stats(),
        "cache": {
            "ttl_seconds": settings.cache_ttl_seconds
        },
        "settings": {
            "rate_limit_per_minute": settings.rate_limit_per_minute,
            "max_log_file_size_mb": settings.max_log_file_size_mb
        }
    }

