"""Endpoints для аналитики"""
from fastapi import APIRouter, Depends, Query, Request
from typing import Dict, Any, Optional
from datetime import datetime, timedelta, timezone
from collections import defaultdict

from app.models import StatsResponse, LogLevel
from app.config import settings
from app.security import verify_api_key
from app.storage import read_logs_from_file
from app.cache import Cache

router = APIRouter()


def get_cache(request: Request) -> Cache:
    return request.app.state.cache


@router.get("/stats", tags=["Analytics"], response_model=StatsResponse, dependencies=[Depends(verify_api_key)])
def get_stats(
    request: Request,
    hours: Optional[int] = Query(24, ge=1, le=720, description="Статистика за последние N часов (1-720)"),
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Расширенная статистика по логам"""
    cache_key = f"stats_{hours}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    logs = read_logs_from_file(cache=cache)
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


@router.get("/services", tags=["Analytics"], dependencies=[Depends(verify_api_key)])
def get_services(
    request: Request,
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Возвращает список всех сервисов, которые отправляли логи"""
    logs = read_logs_from_file(cache=cache)
    services = set()
    
    for log in logs:
        service = log.get("service")
        if service:
            services.add(service)
    
    return {
        "services": sorted(list(services)),
        "count": len(services)
    }

