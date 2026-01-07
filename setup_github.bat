@echo off
REM Скрипт для быстрой настройки GitHub репозитория
REM Использование: setup_github.bat

echo ========================================
echo   Настройка GitHub репозитория
echo ========================================
echo.

REM Проверка наличия Git
git --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ОШИБКА] Git не установлен!
    echo.
    echo Установите Git с https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)

echo [OK] Git установлен
echo.

REM Инициализация git (если еще не сделано)
if not exist .git (
    echo Инициализация git репозитория...
    git init
    echo [OK] Git инициализирован
) else (
    echo [OK] Git уже инициализирован
)
echo.

REM Добавление файлов
echo Добавление файлов...
git add .
echo [OK] Файлы добавлены
echo.

REM Создание коммита
echo Создание коммита...
git commit -m "Initial commit: Log Analyzer API v2.0"
if %ERRORLEVEL% NEQ 0 (
    echo [ПРЕДУПРЕЖДЕНИЕ] Возможно, нет изменений для коммита
) else (
    echo [OK] Коммит создан
)
echo.

echo ========================================
echo   Следующие шаги:
echo ========================================
echo.
echo 1. Создайте репозиторий на GitHub.com:
echo    - Название: log-analyzer-api
echo    - Описание: Professional centralized log monitoring system
echo    - Public (публичный)
echo.
echo 2. После создания репозитория выполните:
echo    git remote add origin https://github.com/YOUR_USERNAME/log-analyzer-api.git
echo    git branch -M main
echo    git push -u origin main
echo.
echo    (Замените YOUR_USERNAME на ваш GitHub username)
echo.
echo ========================================
echo.
echo Подробная инструкция в файле: GITHUB_SETUP.md
echo.
pause

