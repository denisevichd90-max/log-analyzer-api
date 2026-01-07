# 🧪 Руководство по тестированию Log Analyzer

## Быстрый старт

### 1. Установка зависимостей для тестирования

```bash
pip install -r requirements.txt
pip install pytest pytest-cov requests
```

Или добавьте тестовые зависимости в `requirements.txt`:

```txt
pytest>=7.4.0
pytest-cov>=4.1.0
pytest-asyncio>=0.21.0
httpx>=0.24.0
```

### 2. Запуск автоматических тестов

```bash
# Все тесты
pytest test_main.py -v

# С покрытием кода
pytest test_main.py --cov=main --cov-report=html

# Конкретный тест
pytest test_main.py::TestLogEndpoints::test_post_log_success -v
```

### 3. Ручное тестирование

```bash
# 1. Запустите приложение в одном терминале
uvicorn main:app --reload

# 2. В другом терминале запустите скрипт
python test_manual.py
```

---

## 📋 Типы тестов

### Unit тесты (`test_main.py`)

Тестируют отдельные функции и endpoints:

- ✅ Базовые endpoints (/, /health)
- ✅ Отправка и получение логов
- ✅ Фильтрация и поиск
- ✅ Обнаружение инцидентов
- ✅ Статистика
- ✅ Безопасность (API ключи)

### Ручные тесты (`test_manual.py`)

Интерактивный скрипт для проверки работы API:

- Проверка всех endpoints
- Тестирование с реальными данными
- Визуальная проверка ответов
- Тестирование безопасности

---

## 🔍 Детальное тестирование

### Тест 1: Проверка запуска приложения

```bash
# Запустите приложение
uvicorn main:app --reload

# В другом терминале проверьте
curl http://localhost:8000/
curl http://localhost:8000/health
```

**Ожидаемый результат:**
```json
{
  "message": "Log Analyzer API",
  "status": "running",
  "version": "1.0.0"
}
```

### Тест 2: Отправка логов

```bash
curl -X POST "http://localhost:8000/log" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "level": "ERROR",
    "service": "auth-service",
    "message": "Authentication failed"
  }'
```

**Ожидаемый результат:**
```json
{
  "status": "log saved",
  "timestamp": "2024-01-06T12:00:00.000000+00:00"
}
```

### Тест 3: Получение логов

```bash
curl -X GET "http://localhost:8000/logs" \
  -H "X-API-Key: your-api-key"
```

### Тест 4: Фильтрация логов

```bash
# По сервису
curl "http://localhost:8000/logs?service=auth-service" \
  -H "X-API-Key: your-api-key"

# По уровню
curl "http://localhost:8000/logs?level=ERROR" \
  -H "X-API-Key: your-api-key"

# Поиск по тексту
curl "http://localhost:8000/logs?search=timeout" \
  -H "X-API-Key: your-api-key"

# За последние 2 часа
curl "http://localhost:8000/logs?hours=2" \
  -H "X-API-Key: your-api-key"
```

### Тест 5: Проверка инцидентов

```bash
curl -X GET "http://localhost:8000/incidents" \
  -H "X-API-Key: your-api-key"
```

**Сценарий для инцидента:**
1. Отправьте 3+ ERROR лога за последнюю минуту
2. Проверьте `/incidents`
3. Должен вернуться `"incident": true`

### Тест 6: Статистика

```bash
curl "http://localhost:8000/stats?hours=24" \
  -H "X-API-Key: your-api-key"
```

### Тест 7: Проверка безопасности

```bash
# Без API ключа (должна быть ошибка 401)
curl http://localhost:8000/logs

# С неверным API ключом (должна быть ошибка 403)
curl "http://localhost:8000/logs" \
  -H "X-API-Key: wrong-key"
```

---

## 🐳 Тестирование с Docker

### Тестирование Docker образа

```bash
# Собрать образ
docker build -t log-analyzer-test .

# Запустить контейнер
docker run -d \
  -p 8000:8000 \
  -e API_KEY=test-key \
  --name log-analyzer-test \
  log-analyzer-test

# Запустить тесты (в другом терминале)
python test_manual.py

# Остановить контейнер
docker stop log-analyzer-test
docker rm log-analyzer-test
```

### Тестирование Docker Compose

```bash
# Запустить
docker-compose up -d

# Проверить логи
docker-compose logs -f

# Запустить тесты
python test_manual.py

# Остановить
docker-compose down
```

---

## 📊 Покрытие кода

### Генерация отчета о покрытии

```bash
# Установить pytest-cov
pip install pytest-cov

# Запустить тесты с покрытием
pytest test_main.py --cov=main --cov-report=html

# Открыть отчет
# Откроется файл htmlcov/index.html
```

**Цель:** Покрытие > 80%

---

## 🔧 Настройка для тестирования

### Переменные окружения для тестов

Создайте файл `.env.test`:

```env
API_KEY=test-api-key-123
RATE_LIMIT_PER_MINUTE=1000
INCIDENT_TIME_WINDOW_SECONDS=60
INCIDENT_ERROR_THRESHOLD=3
LOG_FILE=test_logs.json
```

Используйте в тестах:
```bash
export $(cat .env.test | xargs) && pytest
```

---

## 📝 Чеклист тестирования

### Функциональное тестирование
- [ ] Приложение запускается без ошибок
- [ ] Все endpoints отвечают
- [ ] Логи успешно сохраняются
- [ ] Логи успешно читаются
- [ ] Фильтрация работает корректно
- [ ] Поиск работает корректно
- [ ] Инциденты обнаруживаются правильно
- [ ] Статистика считается верно

### Тестирование безопасности
- [ ] Endpoints защищены API ключом
- [ ] Неверный API ключ отклоняется
- [ ] Rate limiting работает
- [ ] Валидация входных данных

### Тестирование производительности
- [ ] Быстрая обработка запросов (< 100ms)
- [ ] Корректная работа с большим количеством логов
- [ ] Нет утечек памяти

### Интеграционное тестирование
- [ ] Работа с Docker
- [ ] Работа с Docker Compose
- [ ] Интеграция с внешними сервисами

---

## 🐛 Устранение проблем

### Проблема: Тесты не запускаются

**Решение:**
```bash
# Проверьте версию Python (должна быть 3.8+)
python --version

# Переустановите зависимости
pip install --upgrade -r requirements.txt
pip install pytest pytest-cov
```

### Проблема: Ошибки импорта

**Решение:**
```bash
# Убедитесь, что вы в правильной директории
cd log_analyzer

# Установите пакет в режиме разработки
pip install -e .
```

### Проблема: Тесты падают с ошибкой подключения

**Решение:**
- Убедитесь, что приложение запущено
- Проверьте URL в тестах
- Проверьте, не занят ли порт 8000

---

## 📚 Дополнительные ресурсы

- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Pytest Documentation](https://docs.pytest.org/)
- [API Testing Best Practices](https://www.postman.com/api-platform/api-testing/)

---

**Успешного тестирования! 🚀**



