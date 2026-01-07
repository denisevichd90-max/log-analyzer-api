"""Вспомогательные функции"""
from datetime import datetime, timezone


def get_current_timestamp() -> str:
    """Возвращает текущую временную метку в UTC"""
    return datetime.now(timezone.utc).isoformat()

