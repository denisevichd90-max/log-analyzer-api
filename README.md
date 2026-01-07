# 📊 Log Analyzer - Централизованная система мониторинга логов

[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**Профессиональное решение для централизованного сбора, хранения и мониторинга логов в микросервисной архитектуре.**

---

## ✨ Основные возможности

- 🔄 **Централизованное логирование** - Единая точка сбора логов от всех ваших сервисов
- 🚨 **Автоматическое обнаружение инцидентов** - Мониторинг всплесков ошибок в реальном времени
- 📈 **Анализ и статистика** - Детальная информация о логах и сервисах
- 🔍 **Поиск и фильтрация** - Быстрый поиск по уровню, сервису, времени
- 💾 **Надежное хранение** - JSON-формат с временными метками
- 🔐 **Безопасность** - API ключи и rate limiting
- 🐳 **Docker-ready** - Готов к развертыванию в контейнерах
- 📚 **RESTful API** - Полная документация через Swagger UI

---

## 🚀 Быстрый старт

### Требования

- Python 3.8 или выше
- pip

### Установка

```bash
# Клонировать репозиторий
git clone <repository-url>
cd log_analyzer

# Установить зависимости
pip install -r requirements.txt

# Настроить переменные окружения (опционально)
cp .env.example .env
# Отредактировать .env файл при необходимости

# Запустить приложение
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Приложение будет доступно по адресу:
- **API**: http://localhost:8000
- **Документация Swagger**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

## 📖 Использование

### Отправка лога

```bash
curl -X POST "http://localhost:8000/log" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "level": "ERROR",
    "service": "auth-service",
    "message": "Authentication failed for user: john@example.com"
  }'
```

### Получение всех логов

```bash
curl -X GET "http://localhost:8000/logs?service=auth-service&level=ERROR" \
  -H "X-API-Key: your-api-key"
```

### Проверка инцидентов

```bash
curl -X GET "http://localhost:8000/incidents" \
  -H "X-API-Key: your-api-key"
```

### Получение статистики

```bash
curl -X GET "http://localhost:8000/stats?hours=24" \
  -H "X-API-Key: your-api-key"
```

---

## 🔧 Конфигурация

Настройки приложения можно изменить через переменные окружения в файле `.env`:

```env
# Безопасность
API_KEY=your-secret-api-key-here
RATE_LIMIT_PER_MINUTE=100

# Настройки инцидентов
INCIDENT_TIME_WINDOW_SECONDS=60
INCIDENT_ERROR_THRESHOLD=3

# Файл логов
LOG_FILE=logs.json

# Сервер
HOST=0.0.0.0
PORT=8000
```

---

## 🐳 Docker

### Запуск через Docker

```bash
# Собрать образ
docker build -t log-analyzer .

# Запустить контейнер
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/logs.json:/app/logs.json \
  -e API_KEY=your-secret-key \
  --name log-analyzer \
  log-analyzer
```

### Docker Compose

```bash
docker-compose up -d
```

---

## 📡 API Endpoints

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `GET` | `/` | Статус сервера |
| `GET` | `/health` | Health check |
| `POST` | `/log` | Отправить лог |
| `GET` | `/logs` | Получить логи (с фильтрами) |
| `GET` | `/incidents` | Проверить инциденты |
| `GET` | `/stats` | Получить статистику |
| `GET` | `/docs` | Swagger документация |

Полная документация доступна на `/docs` после запуска приложения.

---

## 💼 Сценарии использования

### 1. Мониторинг микросервисов
Централизованный сбор логов от всех сервисов для быстрой диагностики проблем.

### 2. Автоматические алерты
Интеграция с системами уведомлений (Slack, Telegram, PagerDuty) для раннего предупреждения об инцидентах.

### 3. Анализ производительности
Отслеживание паттернов ошибок и анализ трендов для оптимизации работы системы.

### 4. Compliance и аудит
Хранение всех событий для соответствия требованиям безопасности и аудита.

---

## 🔐 Безопасность

- ✅ API ключи для защиты endpoints
- ✅ Rate limiting для предотвращения злоупотреблений
- ✅ Валидация входящих данных через Pydantic
- ✅ Безопасное логирование без чувствительных данных

---

## 📊 Производительность

- Обработка тысяч логов в секунду
- Оптимизированное чтение файлов
- Минимальные задержки API (< 10ms)
- Поддержка горизонтального масштабирования

---

## 🛠️ Интеграция

### Python клиент

```python
import requests

class LogAnalyzerClient:
    def __init__(self, base_url: str, api_key: str):
        self.base_url = base_url
        self.headers = {"X-API-Key": api_key}
    
    def send_log(self, level: str, service: str, message: str):
        response = requests.post(
            f"{self.base_url}/log",
            json={"level": level, "service": service, "message": message},
            headers=self.headers
        )
        return response.json()

# Использование
client = LogAnalyzerClient("http://localhost:8000", "your-api-key")
client.send_log("ERROR", "auth-service", "Login failed")
```

---

## 📈 Дорожная карта

- [ ] Поддержка баз данных (PostgreSQL, MongoDB)
- [ ] Web UI для визуализации
- [ ] Webhooks для интеграций
- [ ] Графики и дашборды
- [ ] Экспорт в различные форматы
- [ ] Кластеризация и репликация

---

## 🤝 Поддержка

- 📧 Email: denisevichd90@gmail.com
- 💬 Telegram: [@gangflow1](https://t.me/gangflow1)
- 📖 Документация: `/docs`
- 🐛 Issues: [GitHub Issues](https://github.com/denisevichd90-max/log-analyzer-api/issues)

---

## 💰 Коммерческая лицензия

Этот продукт доступен для коммерческого использования.

### Цена: $140

### Что входит:
- ✅ Полный исходный код (Python/FastAPI)
- ✅ Подробная документация (README, DEPLOYMENT, EXAMPLES)
- ✅ Docker конфигурация (Dockerfile, docker-compose.yml)
- ✅ Примеры использования и интеграции
- ✅ Тесты и скрипты для тестирования
- ✅ Поддержка 30 дней
- ✅ Лицензия на коммерческое использование

### Как купить:

**Свяжитесь со мной:**
- 📧 Email: denisevichd90@gmail.com
- 💬 Telegram: [@gangflow1](https://t.me/gangflow1)

**Способы оплаты:**
- 💰 Криптовалюта (Bitcoin, USDT, Ethereum)
- 💳 PayPal (если доступен в вашей стране)
- 🏦 Банковский перевод (SWIFT)
- 💸 Другие способы (обсудим индивидуально)

**После оплаты вы получите:**
1. Полный доступ к приватному репозиторию с коммерческой лицензией
2. Лицензию на коммерческое использование
3. Поддержку в течение 30 дней
4. Все обновления версии 2.0

---

## 📝 Лицензия

Этот проект распространяется под лицензией MIT для некоммерческого использования. Для коммерческого использования требуется приобретение лицензии. См. файл [LICENSE](LICENSE) для подробностей.

---

## 👨‍💻 Автор

Разработано с ❤️ для эффективного мониторинга и анализа логов.

**Контакты:**
- 📧 Email: denisevichd90@gmail.com
- 💬 Telegram: [@gangflow1](https://t.me/gangflow1)

---

**⭐ Если проект полезен, поставьте звезду!**

**💼 Заинтересованы в коммерческом использовании? Свяжитесь со мной!**



