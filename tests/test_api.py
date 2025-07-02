import pytest
from fastapi.testclient import TestClient
from app.main import app
import json
from datetime import datetime, timezone, timedelta

client = TestClient(app)

class TestSession:
    """Тесты для работы с сессиями"""
    
    def test_create_session(self):
        """Тест создания новой сессии"""
        response = client.post("/session")
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert len(data["token"]) == 36  # UUID длина

    def test_get_session(self):
        """Тест получения данных сессии"""
        # Создаем сессию
        response = client.post("/session")
        token = response.json()["token"]
        
        # Получаем данные сессии
        response = client.get(f"/session/{token}")
        assert response.status_code == 200
        data = response.json()
        assert data["answers"] == []
        assert data["questions_asked"] == []
        assert data["completed"] == False
        assert "created_at" in data

    def test_save_answer(self):
        """Тест сохранения ответа в сессии"""
        # Создаем сессию
        response = client.post("/session")
        token = response.json()["token"]
        
        # Сохраняем ответ
        answer = {"question": "Тестовый вопрос", "answer": "Тестовый ответ", "type": "technical"}
        response = client.post(f"/session/{token}/answer", json=answer)
        assert response.status_code == 200
        assert response.json()["status"] == "saved"
        
        # Проверяем что ответ сохранился
        response = client.get(f"/session/{token}")
        data = response.json()
        assert len(data["answers"]) == 1
        assert data["answers"][0] == answer

    def test_complete_session(self):
        """Тест завершения сессии"""
        # Создаем сессию
        response = client.post("/session")
        token = response.json()["token"]
        
        # Завершаем сессию
        response = client.post(f"/session/{token}/complete")
        assert response.status_code == 200
        assert response.json()["status"] == "completed"
        
        # Проверяем что сессия помечена как завершенная
        response = client.get(f"/session/{token}")
        data = response.json()
        assert data["completed"] == True

    def test_session_not_found(self):
        """Тест обращения к несуществующей сессии"""
        response = client.get("/session/nonexistent-token")
        assert response.status_code == 404
        assert "не найдена" in response.json()["detail"]

    def test_answer_to_completed_session(self):
        """Тест попытки ответить в завершенную сессию"""
        # Создаем и завершаем сессию
        response = client.post("/session")
        token = response.json()["token"]
        client.post(f"/session/{token}/complete")
        
        # Пытаемся добавить ответ
        answer = {"question": "Вопрос", "answer": "Ответ"}
        response = client.post(f"/session/{token}/answer", json=answer)
        assert response.status_code == 403
        assert "завершён" in response.json()["detail"]

class TestResults:
    """Тесты для работы с результатами"""
    
    def test_get_result_completed_session(self):
        """Тест получения результата завершенной сессии"""
        # Создаем сессию с ответами
        response = client.post("/session")
        token = response.json()["token"]
        
        # Добавляем несколько ответов
        answers = [
            {"question": "Вопрос 1", "answer": "Подробный ответ с опытом работы в команде над проектом", "type": "technical"},
            {"question": "Вопрос 2", "answer": "Краткий ответ", "type": "soft"}
        ]
        for answer in answers:
            client.post(f"/session/{token}/answer", json=answer)
        
        # Завершаем сессию
        client.post(f"/session/{token}/complete")
        
        # Получаем результат
        response = client.get(f"/result/{token}")
        assert response.status_code == 200
        data = response.json()
        assert "score" in data
        assert "details" in data
        assert isinstance(data["score"], int)
        assert 0 <= data["score"] <= 100

    def test_get_result_not_completed(self):
        """Тест получения результата незавершенной сессии"""
        response = client.post("/session")
        token = response.json()["token"]
        
        response = client.get(f"/result/{token}")
        assert response.status_code == 400
        assert "не завершён" in response.json()["detail"]

class TestAeonEndpoints:
    """Тесты для AEON эндпоинтов"""
    
    def mock_openai_response(self, monkeypatch, content):
        """Мокаем ответ от OpenAI API"""
        class MockResponse:
            def raise_for_status(self):
                pass
            def json(self):
                return {"choices": [{"message": {"content": content}}]}
        
        class MockAsyncClient:
            async def __aenter__(self):
                return self
            async def __aexit__(self, exc_type, exc, tb):
                pass
            async def post(self, *args, **kwargs):
                return MockResponse()
        
        monkeypatch.setattr("httpx.AsyncClient", MockAsyncClient)

    def test_aeon_question_with_session(self, monkeypatch):
        """Тест генерации вопроса с токеном сессии"""
        self.mock_openai_response(monkeypatch, '{"question": "Расскажите о своем опыте работы", "type": "technical"}')
        
        # Создаем сессию
        response = client.post("/session")
        token = response.json()["token"]
        
        # Тестируем правильный формат с токеном в URL
        payload = {
            "candidate": "Иван Петров",
            "position": "Python Developer"
        }
        
        response = client.post(f"/aeon/question/{token}", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "question" in data
        assert "type" in data

class TestStats:
    """Тесты для статистики"""
    
    def test_get_stats(self):
        """Тест получения статистики"""
        response = client.get("/stats")
        assert response.status_code == 200
        data = response.json()
        assert "sessions" in data
        assert "answers" in data
        assert "avg_score" in data
        assert "completed" in data

def test_integration_full_interview_flow():
    """Интеграционный тест полного процесса интервью"""
    # 1. Создаем сессию
    response = client.post("/session")
    assert response.status_code == 200
    token = response.json()["token"]
    
    # 2. Добавляем несколько ответов
    answers = [
        {"question": "Расскажите о себе", "answer": "Я опытный разработчик с 5 годами опыта в Python", "type": "soft"},
        {"question": "Какие технологии знаете?", "answer": "Python, FastAPI, PostgreSQL, Docker, опыт работы в команде", "type": "technical"},
        {"question": "Опишите сложный проект", "answer": "Разрабатывал микросервисную архитектуру для e-commerce с высокой нагрузкой", "type": "technical"}
    ]
    
    for answer in answers:
        response = client.post(f"/session/{token}/answer", json=answer)
        assert response.status_code == 200
    
    # 3. Завершаем сессию
    response = client.post(f"/session/{token}/complete")
    assert response.status_code == 200
    
    # 4. Получаем результат
    response = client.get(f"/result/{token}")
    assert response.status_code == 200
    result = response.json()
    assert result["score"] > 0  # Должна быть некоторая оценка за ответы
    
    # 5. Проверяем статистику
    response = client.get("/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["sessions"] >= 1
    assert stats["completed"] >= 1

def test_token_expiry():
    """Тест обращения с истекшим токеном"""
    # Создаем сессию
    response = client.post("/session")
    token = response.json()["token"]
    
    # Принудительно истекает срок действия
    from app.api import sessions
    sessions[token]["created_at"] = datetime.now(timezone.utc) - timedelta(hours=2)
    
    # Любой запрос с истёкшим токеном должен возвращать 403
    response = client.get(f"/session/{token}")
    assert response.status_code == 403
    assert "истёк" in response.json()["detail"]

def test_score_calculation():
    """Тест расчета оценки на основе ответов"""
    # Создаем сессию
    response = client.post("/session")
    token = response.json()["token"]
    
    # Добавляем ответы разного качества
    answers = [
        {"question": "Q1", "answer": "Очень подробный ответ с множеством деталей о моем опыте работы в команде над сложными проектами с использованием современных технологий и методологий разработки", "type": "technical"},
        {"question": "Q2", "answer": "Краткий ответ с опытом", "type": "soft"},
        {"question": "Q3", "answer": "Да", "type": "technical"}
    ]
    
    for answer in answers:
        client.post(f"/session/{token}/answer", json=answer)
    
    # Завершаем сессию и получаем результат
    client.post(f"/session/{token}/complete")
    response = client.get(f"/result/{token}")
    
    assert response.status_code == 200
    data = response.json()
    score = data["score"]
    assert 0 <= score <= 100
    assert score > 0  # Должна быть некоторая оценка за ответы 