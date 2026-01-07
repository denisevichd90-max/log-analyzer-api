#!/bin/bash

# Быстрый скрипт для тестирования Log Analyzer
# Использование: ./quick_test.sh

echo "🧪 Быстрое тестирование Log Analyzer API"
echo "========================================"
echo ""

BASE_URL="http://localhost:8000"
API_KEY="${API_KEY:-test-api-key-123}"

# Цвета для вывода
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Функция для проверки ответа
check_response() {
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ Успешно${NC}"
    else
        echo -e "${RED}❌ Ошибка${NC}"
    fi
}

# Проверка доступности сервера
echo "1. Проверка доступности сервера..."
curl -s "$BASE_URL/" > /dev/null
check_response

# Health check
echo ""
echo "2. Health check..."
curl -s "$BASE_URL/health" | python -m json.tool
check_response

# Отправка тестового лога
echo ""
echo "3. Отправка тестового лога..."
curl -s -X POST "$BASE_URL/log" \
    -H "Content-Type: application/json" \
    -H "X-API-Key: $API_KEY" \
    -d '{
        "level": "INFO",
        "service": "test-service",
        "message": "Test log from quick_test.sh"
    }' | python -m json.tool
check_response

# Получение логов
echo ""
echo "4. Получение логов..."
curl -s "$BASE_URL/logs" \
    -H "X-API-Key: $API_KEY" | python -m json.tool | head -20
check_response

# Проверка инцидентов
echo ""
echo "5. Проверка инцидентов..."
curl -s "$BASE_URL/incidents" \
    -H "X-API-Key: $API_KEY" | python -m json.tool
check_response

# Статистика
echo ""
echo "6. Получение статистики..."
curl -s "$BASE_URL/stats?hours=24" \
    -H "X-API-Key: $API_KEY" | python -m json.tool
check_response

echo ""
echo "========================================"
echo -e "${GREEN}✅ Тестирование завершено!${NC}"
echo ""
echo "Для детального тестирования используйте:"
echo "  python test_manual.py"
echo "или"
echo "  pytest test_main.py -v"



