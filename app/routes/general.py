"""Общие endpoints"""
from fastapi import APIRouter, Depends, Request
from typing import Dict, Any
import time
from pathlib import Path

from app.config import settings
from app.storage import read_logs_from_file, get_file_size_mb, LOG_FILE
from app.cache import Cache
from app.metrics import Metrics

router = APIRouter()


def get_cache(request: Request) -> Cache:
    return request.app.state.cache


def get_metrics(request: Request) -> Metrics:
    return request.app.state.metrics


@router.get("/", tags=["General"])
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


@router.get("/health", tags=["General"])
def health_check(
    cache: Cache = Depends(get_cache),
    metrics: Metrics = Depends(get_metrics)
) -> Dict[str, Any]:
    """Расширенный health check с детальной информацией"""
    try:
        log_count = len(read_logs_from_file(use_cache=False))
        file_size_mb = get_file_size_mb(LOG_FILE)
        
        return {
            "status": "healthy",
            "version": "2.0.0",
            "log_file_exists": LOG_FILE.exists(),
            "total_logs": log_count,
            "log_file_size_mb": round(file_size_mb, 2),
            "max_file_size_mb": settings.max_log_file_size_mb,
            "cache_size": len(cache._cache),
            "uptime_seconds": int(time.time() - metrics.request_count * 0.1) if metrics.request_count > 0 else 0
        }
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка при проверке здоровья: {e}")
        return {
            "status": "unhealthy",
            "error": str(e)
        }

