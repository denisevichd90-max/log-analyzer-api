# 📚 Примеры использования Log Analyzer

## Пример 1: Базовое логирование из Python приложения

```python
import requests
import logging

# Конфигурация
LOG_ANALYZER_URL = "http://localhost:8000"
API_KEY = "your-api-key"

class LogAnalyzerClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.headers = {
            "Content-Type": "application/json",
            "X-API-Key": api_key
        }
    
    def send_log(self, level: str, service: str, message: str):
        """Отправка лога в Log Analyzer"""
        try:
            response = requests.post(
                f"{self.base_url}/log",
                json={
                    "level": level,
                    "service": service,
                    "message": message
                },
                headers=self.headers,
                timeout=5
            )
            response.raise_for_status()
            return response.json()
        except requests.RequestException as e:
            print(f"Ошибка отправки лога: {e}")
            return None

# Использование
client = LogAnalyzerClient(LOG_ANALYZER_URL, API_KEY)

# Примеры логов
client.send_log("INFO", "auth-service", "User logged in successfully")
client.send_log("ERROR", "payment-service", "Payment gateway timeout")
client.send_log("WARNING", "auth-service", "Failed login attempt from 192.168.1.1")
```

## Пример 2: Интеграция с существующим приложением FastAPI

```python
from fastapi import FastAPI, HTTPException
import requests

app = FastAPI()
LOG_ANALYZER_URL = "http://log-analyzer:8000"
API_KEY = "your-api-key"

@app.middleware("http")
async def log_requests(request, call_next):
    """Middleware для логирования всех запросов"""
    try:
        response = await call_next(request)
        
        # Отправляем лог в Log Analyzer
        log_level = "ERROR" if response.status_code >= 500 else "INFO"
        requests.post(
            f"{LOG_ANALYZER_URL}/log",
            json={
                "level": log_level,
                "service": "api-gateway",
                "message": f"{request.method} {request.url.path} - {response.status_code}"
            },
            headers={"X-API-Key": API_KEY},
            timeout=2
        )
        
        return response
    except Exception:
        return await call_next(request)

@app.get("/users/{user_id}")
async def get_user(user_id: int):
    try:
        # Ваша бизнес-логика
        user = {"id": user_id, "name": "John"}
        return user
    except Exception as e:
        # Логирование ошибки
        requests.post(
            f"{LOG_ANALYZER_URL}/log",
            json={
                "level": "ERROR",
                "service": "user-service",
                "message": f"Failed to get user {user_id}: {str(e)}"
            },
            headers={"X-API-Key": API_KEY}
        )
        raise HTTPException(status_code=500, detail=str(e))
```

## Пример 3: Мониторинг инцидентов с уведомлениями

```python
import requests
import time
from typing import Optional

def check_and_alert_incidents(
    log_analyzer_url: str,
    api_key: str,
    webhook_url: Optional[str] = None
):
    """Проверка инцидентов и отправка уведомлений"""
    
    response = requests.get(
        f"{log_analyzer_url}/incidents",
        headers={"X-API-Key": api_key}
    )
    data = response.json()
    
    if data["incident"]:
        message = f"🚨 ИНЦИДЕНТ ОБНАРУЖЕН!\n\n"
        message += f"Ошибок: {data['error_count']}\n"
        message += f"За период: {data['time_window_seconds']} секунд\n"
        message += f"Порог: {data['threshold']}"
        
        print(message)
        
        # Отправка в Slack/Telegram/Discord
        if webhook_url:
            requests.post(
                webhook_url,
                json={"text": message}
            )

# Мониторинг в цикле
while True:
    check_and_alert_incidents(
        "http://localhost:8000",
        "your-api-key",
        webhook_url="https://hooks.slack.com/services/YOUR/WEBHOOK/URL"
    )
    time.sleep(60)  # Проверка каждую минуту
```

## Пример 4: Получение статистики и построение отчетов

```python
import requests
from datetime import datetime

def get_log_statistics(log_analyzer_url: str, api_key: str, hours: int = 24):
    """Получение статистики за указанный период"""
    
    response = requests.get(
        f"{log_analyzer_url}/stats",
        params={"hours": hours},
        headers={"X-API-Key": api_key}
    )
    return response.json()

# Использование
stats = get_log_statistics("http://localhost:8000", "your-api-key", hours=24)

print("📊 Статистика логов за 24 часа:")
print(f"Всего логов: {stats['total_logs']}")
print(f"\nПо уровням:")
for level, count in stats['logs_by_level'].items():
    print(f"  {level}: {count}")

print(f"\nПо сервисам:")
for service, count in stats['logs_by_service'].items():
    print(f"  {service}: {count}")

print(f"\nОшибок за час: {stats['errors_last_hour']}")
print(f"Ошибок за 24 часа: {stats['errors_last_24h']}")

print("\nТоп-5 ошибок:")
for i, error in enumerate(stats['most_common_errors'], 1):
    print(f"  {i}. {error['message']} ({error['count']} раз)")
```

## Пример 5: Фильтрация и поиск логов

```python
import requests

def search_logs(
    log_analyzer_url: str,
    api_key: str,
    service: Optional[str] = None,
    level: Optional[str] = None,
    search_text: Optional[str] = None,
    hours: Optional[int] = None
):
    """Поиск логов с фильтрами"""
    
    params = {}
    if service:
        params["service"] = service
    if level:
        params["level"] = level
    if search_text:
        params["search"] = search_text
    if hours:
        params["hours"] = hours
    
    response = requests.get(
        f"{log_analyzer_url}/logs",
        params=params,
        headers={"X-API-Key": api_key}
    )
    return response.json()

# Примеры поиска
# Все ERROR логи от auth-service за последние 2 часа
error_logs = search_logs(
    "http://localhost:8000",
    "your-api-key",
    service="auth-service",
    level="ERROR",
    hours=2
)

# Поиск по тексту
timeout_logs = search_logs(
    "http://localhost:8000",
    "your-api-key",
    search_text="timeout",
    hours=24
)

print(f"Найдено логов: {error_logs['count']}")
for log in error_logs['logs'][:10]:  # Первые 10
    print(f"[{log['timestamp']}] {log['level']} - {log['service']}: {log['message']}")
```

## Пример 6: Docker Compose интеграция

```yaml
version: '3.8'

services:
  log-analyzer:
    image: log-analyzer:latest
    ports:
      - "8000:8000"
    environment:
      - API_KEY=your-secret-key
    volumes:
      - ./logs:/app/data

  your-app:
    build: .
    environment:
      - LOG_ANALYZER_URL=http://log-analyzer:8000
      - LOG_ANALYZER_API_KEY=your-secret-key
    depends_on:
      - log-analyzer
```

## Пример 7: Bash скрипт для мониторинга

```bash
#!/bin/bash

LOG_ANALYZER_URL="http://localhost:8000"
API_KEY="your-api-key"

# Отправка лога
send_log() {
    level=$1
    service=$2
    message=$3
    
    curl -X POST "${LOG_ANALYZER_URL}/log" \
        -H "Content-Type: application/json" \
        -H "X-API-Key: ${API_KEY}" \
        -d "{
            \"level\": \"${level}\",
            \"service\": \"${service}\",
            \"message\": \"${message}\"
        }"
}

# Проверка инцидентов
check_incidents() {
    response=$(curl -s -X GET "${LOG_ANALYZER_URL}/incidents" \
        -H "X-API-Key: ${API_KEY}")
    
    incident=$(echo $response | jq -r '.incident')
    if [ "$incident" = "true" ]; then
        echo "ALERT: Инцидент обнаружен!"
        echo $response | jq '.'
    fi
}

# Использование
send_log "INFO" "backup-service" "Backup completed successfully"
check_incidents
```

---

**Больше примеров в документации API: http://localhost:8000/docs**



