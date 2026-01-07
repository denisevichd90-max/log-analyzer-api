"""Кэширование"""
import time
from typing import Dict, Any, Optional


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

