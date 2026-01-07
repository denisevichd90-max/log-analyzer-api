"""
Unit и Integration тесты для Log Analyzer API
"""
import pytest
import json
import tempfile
import os
from pathlib import Path
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

# Импортируем приложение
from app.main import app
from app.config import settings
from app.storage import LOG_FILE, read_logs_from_file, write_log_to_file

# Тестовый клиент
client = TestClient(app)

# Тестовый API ключ
TEST_API_KEY = "test-api-key-123"


@pytest.fixture
def temp_log_file():
    """Создает временный файл для логов"""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        temp_file = Path(f.name)
    
    yield temp_file
    
    # Очистка после теста
    if temp_file.exists():
        temp_file.unlink()


@pytest.fixture
def mock_api_key(monkeypatch):
    """Мокает API ключ для тестов"""
    monkeypatch.setattr(settings, "api_key", TEST_API_KEY)
    yield TEST_API_KEY


@pytest.fixture
def sample_logs():
    """Возвращает примеры логов для тестов"""
    now = datetime.now(timezone.utc)
    return [
        {
            "timestamp": now.isoformat(),
            "level": "INFO",
            "service": "auth-service",
            "message": "User logged in"
        },
        {
            "timestamp": (now - timedelta(seconds=30)).isoformat(),
            "level": "ERROR",
            "service": "payment-service",
            "message": "Payment failed"
        },
        {
            "timestamp": (now - timedelta(seconds=120)).isoformat(),
            "level": "ERROR",
            "service": "auth-service",
            "message": "Old error"
        },
    ]


class TestBasicEndpoints:
    """Тесты базовых endpoints"""
    
    def test_root_endpoint(self):
        """Тест корневого endpoint"""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "running"
        assert "version" in data
    
    def test_health_check(self, temp_log_file, monkeypatch):
        """Тест health check endpoint"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] in ["healthy", "unhealthy"]
        assert "total_logs" in data


class TestLogEndpoints:
    """Тесты endpoints для работы с логами"""
    
    def test_post_log_success(self, mock_api_key, temp_log_file, monkeypatch):
        """Тест успешной отправки лога"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        log_data = {
            "level": "INFO",
            "service": "test-service",
            "message": "Test message"
        }
        
        response = client.post(
            "/log",
            json=log_data,
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "log saved"
        assert "timestamp" in data
    
    def test_post_log_missing_api_key(self):
        """Тест отправки лога без API ключа"""
        response = client.post(
            "/log",
            json={
                "level": "INFO",
                "service": "test",
                "message": "test"
            }
        )
        assert response.status_code == 401
    
    def test_post_log_invalid_api_key(self, mock_api_key):
        """Тест отправки лога с неверным API ключом"""
        response = client.post(
            "/log",
            json={
                "level": "INFO",
                "service": "test",
                "message": "test"
            },
            headers={"X-API-Key": "wrong-key"}
        )
        assert response.status_code == 403
    
    def test_post_log_invalid_level(self, mock_api_key):
        """Тест отправки лога с неверным уровнем"""
        response = client.post(
            "/log",
            json={
                "level": "INVALID",
                "service": "test",
                "message": "test"
            },
            headers={"X-API-Key": TEST_API_KEY}
        )
        assert response.status_code == 422
    
    def test_post_log_empty_fields(self, mock_api_key):
        """Тест отправки лога с пустыми полями"""
        response = client.post(
            "/log",
            json={
                "level": "INFO",
                "service": "",
                "message": "test"
            },
            headers={"X-API-Key": TEST_API_KEY}
        )
        assert response.status_code == 422


class TestGetLogs:
    """Тесты получения логов"""
    
    def test_get_logs_with_api_key(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест получения логов с правильным API ключом"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        # Записываем тестовые логи напрямую в файл
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/logs",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert "count" in data
        assert len(data["logs"]) >= len(sample_logs)
    
    def test_get_logs_filter_by_service(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест фильтрации логов по сервису"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/logs?service=auth-service",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(log["service"] == "auth-service" for log in data["logs"])
    
    def test_get_logs_filter_by_level(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест фильтрации логов по уровню"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/logs?level=ERROR",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert all(log["level"] == "ERROR" for log in data["logs"])
    
    def test_get_logs_search(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест поиска по тексту"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/logs?search=Payment",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert any("Payment" in log["message"] for log in data["logs"])
    
    def test_get_logs_filter_by_hours(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест фильтрации по времени"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/logs?hours=1",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        # Проверяем, что все логи свежие
        now = datetime.now(timezone.utc)
        one_hour_ago = now - timedelta(hours=1)
        for log in data["logs"]:
            log_time = datetime.fromisoformat(log["timestamp"].replace('Z', '+00:00'))
            assert log_time >= one_hour_ago


class TestIncidents:
    """Тесты обнаружения инцидентов"""
    
    def test_incidents_no_errors(self, mock_api_key, temp_log_file, monkeypatch):
        """Тест проверки инцидентов без ошибок"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        # Записываем только INFO логи
        write_log_to_file({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "INFO",
            "service": "test",
            "message": "Test"
        })
        
        response = client.get(
            "/incidents",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["incident"] == False
        assert data["error_count"] == 0
    
    def test_incidents_threshold_exceeded(self, mock_api_key, temp_log_file, monkeypatch):
        """Тест обнаружения инцидента при превышении порога"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        monkeypatch.setattr("main.INCIDENT_ERROR_THRESHOLD", 2)
        
        now = datetime.now(timezone.utc)
        
        # Записываем несколько ошибок в последнюю минуту
        for i in range(3):
            write_log_to_file({
                "timestamp": (now - timedelta(seconds=i*10)).isoformat(),
                "level": "ERROR",
                "service": "test",
                "message": f"Error {i}"
            })
        
        response = client.get(
            "/incidents",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["incident"] == True
        assert data["error_count"] >= 2


class TestStats:
    """Тесты статистики"""
    
    def test_stats_endpoint(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест получения статистики"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/stats",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "total_logs" in data
        assert "logs_by_level" in data
        assert "logs_by_service" in data
        assert "errors_last_hour" in data
        assert "most_common_errors" in data
    
    def test_stats_filter_by_hours(self, mock_api_key, temp_log_file, sample_logs, monkeypatch):
        """Тест статистики за определенный период"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        with open(temp_log_file, 'w', encoding='utf-8') as f:
            for log in sample_logs:
                f.write(json.dumps(log, ensure_ascii=False) + "\n")
        
        response = client.get(
            "/stats?hours=1",
            headers={"X-API-Key": TEST_API_KEY}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["period_hours"] == 1


class TestHelperFunctions:
    """Тесты вспомогательных функций"""
    
    def test_read_logs_from_file_empty(self, temp_log_file):
        """Тест чтения пустого файла"""
        logs = read_logs_from_file()
        # Если файл не существует, должен вернуть пустой список
        assert isinstance(logs, list)
    
    def test_write_and_read_log(self, temp_log_file, monkeypatch):
        """Тест записи и чтения лога"""
        monkeypatch.setattr("main.LOG_FILE", temp_log_file)
        
        test_log = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": "INFO",
            "service": "test",
            "message": "Test message"
        }
        
        write_log_to_file(test_log)
        logs = read_logs_from_file()
        
        assert len(logs) > 0
        assert any(log["message"] == "Test message" for log in logs)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

