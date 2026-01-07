@echo off
REM Быстрый скрипт для тестирования Log Analyzer (Windows)
REM Использование: quick_test.bat

echo 🧪 Быстрое тестирование Log Analyzer API
echo ========================================
echo.

set BASE_URL=http://localhost:8000
set API_KEY=%API_KEY%
if "%API_KEY%"=="" set API_KEY=test-api-key-123

REM Проверка доступности сервера
echo 1. Проверка доступности сервера...
curl -s "%BASE_URL%/" > nul
if %ERRORLEVEL% EQU 0 (
    echo ✅ Успешно
) else (
    echo ❌ Ошибка: Убедитесь, что сервер запущен
    exit /b 1
)

REM Health check
echo.
echo 2. Health check...
curl -s "%BASE_URL%/health"

REM Отправка тестового лога
echo.
echo 3. Отправка тестового лога...
curl -s -X POST "%BASE_URL%/log" -H "Content-Type: application/json" -H "X-API-Key: %API_KEY%" -d "{\"level\":\"INFO\",\"service\":\"test-service\",\"message\":\"Test log from quick_test.bat\"}"

REM Получение логов
echo.
echo 4. Получение логов...
curl -s "%BASE_URL%/logs" -H "X-API-Key: %API_KEY%"

REM Проверка инцидентов
echo.
echo 5. Проверка инцидентов...
curl -s "%BASE_URL%/incidents" -H "X-API-Key: %API_KEY%"

REM Статистика
echo.
echo 6. Получение статистики...
curl -s "%BASE_URL%/stats?hours=24" -H "X-API-Key: %API_KEY%"

echo.
echo ========================================
echo ✅ Тестирование завершено!
echo.
echo Для детального тестирования используйте:
echo   python test_manual.py
echo или
echo   pytest test_main.py -v

pause



