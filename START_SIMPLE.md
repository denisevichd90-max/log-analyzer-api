# 🚀 ПРОСТАЯ инструкция по запуску (пошагово)

## ⚠️ Если нет интернета или проблемы с установкой

Пропустите установку зависимостей и используйте упрощенную версию кода (см. ниже)

---

## ✅ ПОШАГОВАЯ ИНСТРУКЦИЯ

### Шаг 1: Откройте PowerShell или CMD

Нажмите `Win + X` и выберите "Windows PowerShell" или "Терминал"

---

### Шаг 2: Перейдите в папку проекта

```powershell
cd C:\Users\admin\Desktop\log_analyzer
```

---

### Шаг 3: Проверьте, установлен ли Python

```powershell
python --version
```

**Должно показать:** `Python 3.8.0` или выше

---

### Шаг 4: Установите зависимости

#### Если есть интернет:

```powershell
pip install fastapi uvicorn pydantic
```

#### Если нет интернета или ошибки:

Используйте файл `main_simple.py` (см. ниже) - он работает с базовыми библиотеками

---

### Шаг 5: Запустите приложение

```powershell
python -m uvicorn main:app --reload
```

**Или:**

```powershell
uvicorn main:app --reload
```

---

### Шаг 6: Откройте браузер

Откройте адрес: **http://localhost:8000/docs**

Должна открыться страница с документацией API (Swagger UI)

---

## 🔧 Если что-то не работает

### Ошибка: "ModuleNotFoundError: No module named 'pydantic_settings'"

**Решение 1:** Установите модуль:
```powershell
pip install pydantic-settings
```

**Решение 2:** Используйте упрощенную версию `main_simple.py` (без этой зависимости)

---

### Ошибка: "ModuleNotFoundError: No module named 'slowapi'"

**Решение 1:** Установите модуль:
```powershell
pip install slowapi
```

**Решение 2:** Используйте упрощенную версию `main_simple.py` (без rate limiting)

---

### Ошибка: "uvicorn: command not found"

**Решение:** Используйте:
```powershell
python -m uvicorn main:app --reload
```

---

### Ошибка: "Port 8000 is already in use"

**Решение:** Используйте другой порт:
```powershell
uvicorn main:app --reload --port 8001
```

---

## 📝 МИНИМАЛЬНЫЙ НАБОР КОМАНД (скопируйте и выполните по порядку)

```powershell
# 1. Перейти в папку
cd C:\Users\admin\Desktop\log_analyzer

# 2. Установить базовые зависимости
pip install fastapi uvicorn pydantic

# 3. Запустить приложение
python -m uvicorn main:app --reload
```

После выполнения команды 3 - откройте браузер: **http://localhost:8000/docs**

---

## ✅ Признаки успешного запуска

После выполнения команды вы должны увидеть:

```
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
```

**ВАЖНО:** Терминал должен оставаться открытым! Не закрывайте его.

---

## 🧪 Проверка работы

1. Откройте браузер
2. Перейдите на: http://localhost:8000/docs
3. Вы должны увидеть красивую страницу с документацией API
4. Попробуйте выполнить тестовый запрос через интерфейс

---

**Если все еще не работает - напишите, какая именно ошибка появляется!**



