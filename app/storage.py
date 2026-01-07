"""Работа с хранилищем логов"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
from functools import lru_cache
from datetime import datetime, timezone
from fastapi import HTTPException

from app.config import settings

logger = logging.getLogger(__name__)

LOG_FILE = Path(settings.log_file)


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


@lru_cache(maxsize=1)
def _read_logs_cached() -> List[Dict[str, Any]]:
    """Кэшированное чтение логов (используется внутри)"""
    return _read_logs_from_file_impl()


def read_logs_from_file(use_cache: bool = True, cache=None) -> List[Dict[str, Any]]:
    """
    Читает все логи из файла с поддержкой кэширования.
    
    Args:
        use_cache: Использовать ли кэш (по умолчанию True)
        cache: Экземпляр кэша (опционально)
        
    Returns:
        Список словарей с логами
    """
    if use_cache and cache:
        cache_key = f"logs_all_{LOG_FILE.stat().st_mtime if LOG_FILE.exists() else 0}"
        cached = cache.get(cache_key)
        if cached is not None:
            return cached
    
    logs = _read_logs_from_file_impl()
    
    if use_cache and cache:
        cache.set(cache_key, logs)
    
    return logs


def write_log_to_file(log_record: Dict[str, Any], batch: bool = False, cache=None) -> None:
    """
    Записывает лог в файл.
    
    Args:
        log_record: Словарь с данными лога
        batch: Если True, запись в batch режиме
        cache: Экземпляр кэша (опционально)
        
    Raises:
        HTTPException: При ошибке записи в файл
    """
    if not check_log_file_size():
        logger.warning("Превышен максимальный размер файла логов")
    
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_record, ensure_ascii=False) + "\n")
        
        # Инвалидация кэша
        if not batch and cache:
            cache.invalidate("logs_")
            _read_logs_cached.cache_clear()
        
    except IOError as e:
        logger.error(f"Ошибка при записи в файл {LOG_FILE}: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения лога: {str(e)}")


def write_logs_batch(log_records: List[Dict[str, Any]], cache=None) -> int:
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
        if cache:
            cache.invalidate("logs_")
            _read_logs_cached.cache_clear()
        
        return written
    except IOError as e:
        logger.error(f"Ошибка при записи batch логов: {e}")
        raise HTTPException(status_code=500, detail=f"Ошибка сохранения логов: {str(e)}")

