# 🚀 Пошаговая инструкция по запуску Log Analyzer

## Шаг 1: Проверка Python

Откройте терминал (PowerShell или CMD) и проверьте версию Python:

```powershell
python --version
```

**Должно быть:** Python 3.8 или выше

Если Python не установлен, скачайте с https://www.python.org/downloads/

---

## Шаг 2: Переход в папку проекта

```powershell
cd C:\Users\admin\Desktop\log_analyzer
```

---

## Шаг 3: Установка зависимостей

Установите все необходимые библиотеки:

```powershell
pip install fastapi uvicorn[standard] pydantic pydantic-settings slowapi python-dotenv
```

**Или используйте файл requirements.txt:**

```powershell
pip install -r requirements.txt
```

**Должно быть установлено:**
- ✅ fastapi
- ✅ uvicorn
- ✅ pydantic
- ✅ pydantic-settings
- ✅ slowapi
- ✅ python-dotenv

---

## Шаг 4: Создание файла конфигурации (опционально)

Создайте файл `.env` в папке проекта (можно скопировать из `env.example`):

```powershell
copy env.example .env
```

Затем откройте `.env` и измените API_KEY на что-то безопасное.

**Минимальный `.env` файл:**
```
API_KEY=my-secret-key-123
```

Если не создадите `.env`, приложение будет использовать значения по умолчанию.

---

## Шаг 5: Запуск приложения

### Вариант 1: Обычный запуск

```powershell
uvicorn main:app --reload
```

### Вариант 2: Запуск с указанием хоста и порта

```powershell
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Вариант 3: Запуск через Python (если uvicorn не работает)

```powershell
python -m uvicorn main:app --reload
```

---

## Шаг 6: Проверка работы

После запуска вы должны увидеть что-то вроде:

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

### Откройте в браузере:

1. **API документация (Swagger UI):**
   ```
   http://localhost:8000/docs
   ```

2. **Корневой endpoint:**
   ```
   http://localhost:8000/
   ```

3. **Health check:**
   ```
   http://localhost:8000/health
   ```

---

## Шаг 7: Тестирование

### Быстрое тестирование через браузер:

1. Откройте http://localhost:8000/docs
2. Найдите endpoint `/log` (POST)
3. Нажмите "Try it out"
4. Введите тестовые данные:
   ```json
   {
     "level": "INFO",
     "service": "test-service",
     "message": "Test message"
   }
   ```
5. В заголовках добавьте: `X-API-Key: change-me-in-production` (или ваш API ключ из .env)
6. Нажмите "Execute"

### Тестирование через скрипт:

В **новом терминале** (приложение должно быть запущено):

```powershell
python test_manual.py
```

---

## ❌ Решение проблем

### Проблема 1: "ModuleNotFoundError"

**Решение:**
```powershell
pip install имя_модуля
```

Например, если ошибка `No module named 'pydantic_settings'`:
```powershell
pip install pydantic-settings
```

### Проблема 2: "uvicorn: command not found"

**Решение:**
```powershell
pip install uvicorn[standard]
```

Или запустите через Python:
```powershell
python -m uvicorn main:app --reload
```

### Проблема 3: "Port 8000 is already in use"

**Решение 1:** Используйте другой порт:
```powershell
uvicorn main:app --reload --port 8001
```

**Решение 2:** Остановите процесс, использующий порт:
```powershell
# Найдите процесс
netstat -ano | findstr :8000

# Убейте процесс (замените PID на номер процесса)
taskkill /PID номер_процесса /F
```

### Проблема 4: "Address already in use"

**Решение:** Измените порт или остановите другой процесс (см. выше)

### Проблема 5: Ошибки импорта при запуске

**Решение:** Установите все зависимости:
```powershell
pip install -r requirements.txt
```

---

## 📋 Чеклист запуска

- [ ] Python 3.8+ установлен
- [ ] Находитесь в папке проекта
- [ ] Все зависимости установлены (`pip install -r requirements.txt`)
- [ ] Файл `.env` создан (опционально)
- [ ] Команда `uvicorn main:app --reload` выполнена
- [ ] Видите сообщение "Uvicorn running on http://..."
- [ ] Открыли http://localhost:8000/docs в браузере
- [ ] Видите Swagger UI с документацией API

---

## 🎯 Быстрый старт (все команды подряд)

```powershell
# 1. Перейти в папку
cd C:\Users\admin\Desktop\log_analyzer

# 2. Установить зависимости
pip install -r requirements.txt

# 3. Запустить
uvicorn main:app --reload
```

---

## 💡 Полезные команды

### Остановка приложения:
Нажмите `Ctrl+C` в терминале, где запущено приложение

### Проверка, что сервер работает:
```powershell
Invoke-WebRequest http://localhost:8000/
```

### Просмотр логов приложения:
Логи выводятся прямо в терминал, где запущено приложение

---

**Если что-то не работает - напишите, какая именно ошибка появляется!** 🔧



