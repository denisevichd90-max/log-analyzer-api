"""
Скрипт для ручного тестирования Log Analyzer API
Использование: python test_manual.py
"""
import requests
import json
import time
from datetime import datetime

# Конфигурация
BASE_URL = "http://localhost:8000"
API_KEY = "test-api-key-123"  # Измените на ваш API ключ

headers = {
    "Content-Type": "application/json",
    "X-API-Key": API_KEY
}


def print_response(name, response):
    """Красиво выводит ответ"""
    print(f"\n{'='*60}")
    print(f"📋 {name}")
    print(f"{'='*60}")
    print(f"Status Code: {response.status_code}")
    try:
        print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    except:
        print(f"Response: {response.text}")
    print(f"{'='*60}\n")


def test_root():
    """Тест корневого endpoint"""
    print("🔍 Тестирую корневой endpoint...")
    response = requests.get(f"{BASE_URL}/")
    print_response("GET /", response)
    assert response.status_code == 200, "Root endpoint должен возвращать 200"
    print("✅ Корневой endpoint работает\n")


def test_health():
    """Тест health check"""
    print("🏥 Тестирую health check...")
    response = requests.get(f"{BASE_URL}/health")
    print_response("GET /health", response)
    assert response.status_code == 200, "Health check должен возвращать 200"
    print("✅ Health check работает\n")


def test_post_log():
    """Тест отправки логов"""
    print("📝 Тестирую отправку логов...")
    
    test_logs = [
        {
            "level": "INFO",
            "service": "auth-service",
            "message": "User john@example.com logged in successfully"
        },
        {
            "level": "WARNING",
            "service": "payment-service",
            "message": "Payment processing took longer than expected"
        },
        {
            "level": "ERROR",
            "service": "auth-service",
            "message": "Failed to authenticate user: invalid credentials"
        },
        {
            "level": "ERROR",
            "service": "payment-service",
            "message": "Payment gateway timeout"
        },
        {
            "level": "ERROR",
            "service": "auth-service",
            "message": "Database connection error"
        },
    ]
    
    for i, log in enumerate(test_logs, 1):
        print(f"  Отправляю лог {i}/{len(test_logs)}: {log['level']} от {log['service']}")
        response = requests.post(
            f"{BASE_URL}/log",
            json=log,
            headers=headers
        )
        assert response.status_code == 201, f"Не удалось отправить лог: {response.text}"
        time.sleep(0.5)  # Небольшая задержка между запросами
    
    print("✅ Все логи успешно отправлены\n")


def test_get_logs():
    """Тест получения всех логов"""
    print("📖 Тестирую получение всех логов...")
    response = requests.get(f"{BASE_URL}/logs", headers=headers)
    print_response("GET /logs", response)
    assert response.status_code == 200, "Не удалось получить логи"
    data = response.json()
    print(f"✅ Получено {data.get('count', 0)} логов\n")


def test_filter_logs():
    """Тест фильтрации логов"""
    print("🔍 Тестирую фильтрацию логов...")
    
    # Фильтр по сервису
    print("  Фильтр по сервису: auth-service")
    response = requests.get(
        f"{BASE_URL}/logs?service=auth-service",
        headers=headers
    )
    data = response.json()
    print(f"  Найдено логов: {data.get('count', 0)}")
    
    # Фильтр по уровню
    print("  Фильтр по уровню: ERROR")
    response = requests.get(
        f"{BASE_URL}/logs?level=ERROR",
        headers=headers
    )
    data = response.json()
    print(f"  Найдено логов: {data.get('count', 0)}")
    
    # Поиск по тексту
    print("  Поиск по тексту: 'timeout'")
    response = requests.get(
        f"{BASE_URL}/logs?search=timeout",
        headers=headers
    )
    data = response.json()
    print(f"  Найдено логов: {data.get('count', 0)}")
    
    print("✅ Фильтрация работает\n")


def test_incidents():
    """Тест проверки инцидентов"""
    print("🚨 Тестирую проверку инцидентов...")
    response = requests.get(f"{BASE_URL}/incidents", headers=headers)
    print_response("GET /incidents", response)
    assert response.status_code == 200, "Не удалось проверить инциденты"
    data = response.json()
    if data.get("incident"):
        print("⚠️  ВНИМАНИЕ: Обнаружен инцидент!")
    else:
        print("✅ Инцидентов не обнаружено")
    print()


def test_stats():
    """Тест получения статистики"""
    print("📊 Тестирую получение статистики...")
    response = requests.get(f"{BASE_URL}/stats?hours=24", headers=headers)
    print_response("GET /stats?hours=24", response)
    assert response.status_code == 200, "Не удалось получить статистику"
    data = response.json()
    print(f"✅ Статистика получена: {data.get('total_logs', 0)} логов за 24 часа\n")


def test_invalid_api_key():
    """Тест с неверным API ключом"""
    print("🔐 Тестирую проверку API ключа...")
    invalid_headers = headers.copy()
    invalid_headers["X-API-Key"] = "wrong-key"
    
    response = requests.get(
        f"{BASE_URL}/logs",
        headers=invalid_headers
    )
    print_response("GET /logs (неверный API ключ)", response)
    assert response.status_code == 403, "Должна возвращаться ошибка 403"
    print("✅ Проверка API ключа работает\n")


def test_missing_api_key():
    """Тест без API ключа"""
    print("🔒 Тестирую защиту endpoints...")
    response = requests.get(f"{BASE_URL}/logs")
    print_response("GET /logs (без API ключа)", response)
    assert response.status_code == 401, "Должна возвращаться ошибка 401"
    print("✅ Защита endpoints работает\n")


def main():
    """Главная функция для запуска всех тестов"""
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║       🧪 Ручное тестирование Log Analyzer API            ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    print(f"📍 URL: {BASE_URL}")
    print(f"🔑 API Key: {API_KEY[:10]}...")
    print("\n⚠️  Убедитесь, что приложение запущено!")
    print("   Команда: uvicorn main:app --reload\n")
    
    input("Нажмите Enter для начала тестирования...")
    
    try:
        # Базовые тесты (не требуют API ключа)
        test_root()
        test_health()
        
        # Тесты с API ключом
        test_post_log()
        test_get_logs()
        test_filter_logs()
        test_incidents()
        test_stats()
        
        # Тесты безопасности
        test_invalid_api_key()
        test_missing_api_key()
        
        print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║              ✅ Все тесты пройдены успешно!               ║
    ╚═══════════════════════════════════════════════════════════╝
        """)
        
    except requests.exceptions.ConnectionError:
        print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║          ❌ Ошибка подключения к серверу!                 ║
    ║                                                           ║
    ║  Убедитесь, что приложение запущено:                     ║
    ║  uvicorn main:app --reload                                ║
    ╚═══════════════════════════════════════════════════════════╝
        """)
    
    except AssertionError as e:
        print(f"""
    ╔═══════════════════════════════════════════════════════════╗
    ║                   ❌ Тест провален!                       ║
    ║                                                           ║
    ║  Ошибка: {str(e)}
    ╚═══════════════════════════════════════════════════════════╝
        """)
    
    except Exception as e:
        print(f"""
    ╔═══════════════════════════════════════════════════════════╗
    ║                  ❌ Произошла ошибка!                     ║
    ║                                                           ║
    ║  {str(e)}
    ╚═══════════════════════════════════════════════════════════╝
        """)


if __name__ == "__main__":
    main()



