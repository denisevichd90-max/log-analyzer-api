"""Endpoints для работы с логами"""
from fastapi import APIRouter, HTTPException, Depends, Request, Query, BackgroundTasks
from fastapi.responses import StreamingResponse, JSONResponse
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, timezone
import csv
import io
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models import Log, LogBatch, LogLevel
from app.config import settings
from app.security import verify_api_key
from app.storage import read_logs_from_file, write_log_to_file, write_logs_batch, LOG_FILE
from app.utils import get_current_timestamp
from app.cache import Cache

router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


def get_cache(request: Request) -> Cache:
    return request.app.state.cache


@router.post("/log", tags=["Logs"], status_code=201, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute}/minute")
def receive_log(
    request: Request,
    log: Log,
    background_tasks: BackgroundTasks,
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Принимает и сохраняет один лог"""
    log_record = {
        "timestamp": get_current_timestamp(),
        "level": log.level.value,
        "service": log.service,
        "message": log.message,
        "metadata": log.metadata or {}
    }
    
    write_log_to_file(log_record, cache=cache)
    
    import logging
    logger = logging.getLogger(__name__)
    background_tasks.add_task(
        logger.info,
        f"Сохранен лог: {log.level.value} от сервиса {log.service}"
    )
    
    return {
        "status": "log saved",
        "timestamp": log_record["timestamp"],
        "id": hash(log_record["timestamp"] + log.service)
    }


@router.post("/logs/batch", tags=["Logs"], status_code=201, dependencies=[Depends(verify_api_key)])
@limiter.limit(f"{settings.rate_limit_per_minute * 10}/minute")
def receive_logs_batch(
    request: Request,
    batch: LogBatch,
    background_tasks: BackgroundTasks,
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Принимает и сохраняет несколько логов одной операцией (до 100)"""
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
    
    written = write_logs_batch(log_records, cache=cache)
    
    import logging
    logger = logging.getLogger(__name__)
    background_tasks.add_task(
        logger.info,
        f"Сохранено {written} логов в batch режиме"
    )
    
    return {
        "status": "logs saved",
        "count": written,
        "timestamp": get_current_timestamp()
    }


@router.get("/logs", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def get_logs(
    request: Request,
    service: Optional[str] = Query(None, description="Фильтр по сервису"),
    level: Optional[str] = Query(None, description="Фильтр по уровню лога"),
    search: Optional[str] = Query(None, description="Поиск по сообщению"),
    hours: Optional[int] = Query(None, ge=1, le=720, description="Логи за последние N часов (1-720)"),
    limit: Optional[int] = Query(1000, ge=1, le=10000, description="Максимальное количество логов (1-10000)"),
    offset: Optional[int] = Query(0, ge=0, description="Смещение для пагинации"),
    sort: Optional[str] = Query("desc", regex="^(asc|desc)$", description="Сортировка по времени"),
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Возвращает логи с расширенной фильтрацией, поиском и пагинацией"""
    cache_key = f"logs_filter_{service}_{level}_{search}_{hours}_{limit}_{offset}_{sort}"
    cached = cache.get(cache_key)
    if cached:
        return cached
    
    logs = read_logs_from_file(cache=cache)
    
    filtered_logs = []
    now = datetime.now(timezone.utc)
    
    for log in logs:
        if "timestamp" not in log:
            continue
        
        if service and log.get("service", "").lower() != service.lower():
            continue
        
        if level and log.get("level", "") != level.upper():
            continue
        
        if hours:
            try:
                log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
                if log_time < now - timedelta(hours=hours):
                    continue
            except (ValueError, KeyError):
                continue
        
        if search and search.lower() not in log.get("message", "").lower():
            continue
        
        filtered_logs.append(log)
    
    reverse = sort == "desc"
    filtered_logs.sort(key=lambda x: x.get("timestamp", ""), reverse=reverse)
    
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
    
    cache.set(cache_key, result)
    return result


@router.get("/logs/export", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def export_logs(
    request: Request,
    format: str = Query("json", regex="^(json|csv)$", description="Формат экспорта"),
    service: Optional[str] = Query(None, description="Фильтр по сервису"),
    level: Optional[str] = Query(None, description="Фильтр по уровню"),
    hours: Optional[int] = Query(24, ge=1, description="Экспорт за последние N часов"),
    cache: Cache = Depends(get_cache)
) -> StreamingResponse:
    """Экспортирует логи в различных форматах (JSON, CSV)"""
    logs = read_logs_from_file(cache=cache)
    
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


@router.delete("/logs", tags=["Logs"], dependencies=[Depends(verify_api_key)])
def clear_logs(
    request: Request,
    confirm: bool = Query(False, description="Подтверждение удаления"),
    older_than_hours: Optional[int] = Query(None, description="Удалить только логи старше N часов"),
    cache: Cache = Depends(get_cache)
) -> Dict[str, Any]:
    """Очищает логи (с подтверждением)"""
    if not confirm:
        raise HTTPException(status_code=400, detail="Подтверждение необходимо (confirm=true)")
    
    import json
    from app.storage import _read_logs_cached
    
    if older_than_hours:
        logs = read_logs_from_file(use_cache=False)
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
        if LOG_FILE.exists():
            LOG_FILE.unlink()
        
        cache.invalidate("logs_")
        _read_logs_cached.cache_clear()
        
        return {
            "status": "all logs deleted",
            "deleted_count": "all"
        }

