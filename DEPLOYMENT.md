# 🚀 Руководство по развертыванию Log Analyzer

## Вариант 1: Локальная установка

### Требования
- Python 3.8+
- pip

### Шаги установки

```bash
# 1. Клонировать репозиторий
git clone <repository-url>
cd log_analyzer

# 2. Создать виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

# 3. Установить зависимости
pip install -r requirements.txt

# 4. Настроить переменные окружения
cp env.example .env
# Отредактировать .env файл, особенно API_KEY

# 5. Запустить приложение
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Приложение будет доступно на http://localhost:8000

---

## Вариант 2: Docker

### Быстрый запуск

```bash
# Собрать образ
docker build -t log-analyzer .

# Запустить контейнер
docker run -d \
  -p 8000:8000 \
  -e API_KEY=your-secret-key \
  -v $(pwd)/logs.json:/app/data/logs.json \
  --name log-analyzer \
  log-analyzer
```

### С Docker Compose

```bash
# 1. Создать .env файл
cp env.example .env
# Отредактировать переменные

# 2. Запустить
docker-compose up -d

# 3. Проверить логи
docker-compose logs -f

# 4. Остановить
docker-compose down
```

---

## Вариант 3: Production на сервере

### Системный сервис (systemd)

Создайте файл `/etc/systemd/system/log-analyzer.service`:

```ini
[Unit]
Description=Log Analyzer API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/opt/log-analyzer
Environment="PATH=/opt/log-analyzer/venv/bin"
EnvironmentFile=/opt/log-analyzer/.env
ExecStart=/opt/log-analyzer/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Затем:

```bash
# Перезагрузить systemd
sudo systemctl daemon-reload

# Запустить сервис
sudo systemctl start log-analyzer

# Включить автозапуск
sudo systemctl enable log-analyzer

# Проверить статус
sudo systemctl status log-analyzer
```

### Nginx reverse proxy

Создайте конфигурацию `/etc/nginx/sites-available/log-analyzer`:

```nginx
server {
    listen 80;
    server_name logs.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Активируйте:

```bash
sudo ln -s /etc/nginx/sites-available/log-analyzer /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### SSL с Let's Encrypt

```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d logs.yourdomain.com
```

---

## Вариант 4: Kubernetes

### Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: log-analyzer
spec:
  replicas: 2
  selector:
    matchLabels:
      app: log-analyzer
  template:
    metadata:
      labels:
        app: log-analyzer
    spec:
      containers:
      - name: log-analyzer
        image: log-analyzer:latest
        ports:
        - containerPort: 8000
        env:
        - name: API_KEY
          valueFrom:
            secretKeyRef:
              name: log-analyzer-secrets
              key: api-key
        volumeMounts:
        - name: logs-storage
          mountPath: /app/data
      volumes:
      - name: logs-storage
        persistentVolumeClaim:
          claimName: logs-pvc
---
apiVersion: v1
kind: Service
metadata:
  name: log-analyzer-service
spec:
  selector:
    app: log-analyzer
  ports:
  - port: 80
    targetPort: 8000
  type: LoadBalancer
```

Применить:

```bash
kubectl apply -f k8s-deployment.yaml
```

---

## Переменные окружения

| Переменная | Описание | По умолчанию |
|-----------|----------|--------------|
| `API_KEY` | Секретный ключ для доступа к API | `change-me-in-production` |
| `RATE_LIMIT_PER_MINUTE` | Лимит запросов в минуту | `100` |
| `INCIDENT_TIME_WINDOW_SECONDS` | Окно времени для обнаружения инцидентов | `60` |
| `INCIDENT_ERROR_THRESHOLD` | Порог количества ошибок для инцидента | `3` |
| `LOG_FILE` | Путь к файлу логов | `logs.json` |
| `HOST` | Хост для привязки | `0.0.0.0` |
| `PORT` | Порт для привязки | `8000` |

---

## Проверка работоспособности

### Health check

```bash
curl http://localhost:8000/health
```

Ожидаемый ответ:

```json
{
  "status": "healthy",
  "log_file_exists": true,
  "total_logs": 0,
  "version": "1.0.0"
}
```

### Тест отправки лога

```bash
curl -X POST "http://localhost:8000/log" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your-api-key" \
  -d '{
    "level": "INFO",
    "service": "test",
    "message": "Test log entry"
  }'
```

### Проверка документации

Откройте в браузере: http://localhost:8000/docs

---

## Мониторинг и логирование

### Логи приложения

Логи приложения выводятся в stdout/stderr. Для production рекомендуется использовать:

```bash
# С systemd
journalctl -u log-analyzer -f

# С Docker
docker logs -f log-analyzer

# Перенаправление в файл
uvicorn main:app > app.log 2>&1
```

### Метрики

- Health endpoint: `/health`
- Статистика: `/stats`
- Инциденты: `/incidents`

Интеграция с Prometheus возможна через экспорт метрик.

---

## Безопасность

### ⚠️ Важно для production

1. **Измените API_KEY** - используйте сложный случайный ключ
2. **Используйте HTTPS** - настройте SSL/TLS
3. **Ограничьте доступ** - используйте firewall
4. **Регулярные обновления** - следите за обновлениями зависимостей
5. **Резервное копирование** - регулярно сохраняйте файл logs.json

### Генерация безопасного API ключа

```bash
# Linux/Mac
openssl rand -hex 32

# Python
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

---

## Устранение неполадок

### Приложение не запускается

1. Проверьте версию Python: `python --version` (должна быть 3.8+)
2. Установлены ли зависимости: `pip list`
3. Проверьте логи ошибок

### Ошибки подключения

1. Проверьте, что порт не занят: `netstat -tulpn | grep 8000`
2. Проверьте firewall правила
3. Убедитесь, что хост правильный (0.0.0.0 для всех интерфейсов)

### Проблемы с файлом логов

1. Проверьте права доступа к файлу
2. Убедитесь, что достаточно места на диске
3. Проверьте формат JSON в существующем файле

---

**Нужна помощь? Откройте issue на GitHub или свяжитесь с поддержкой.**



