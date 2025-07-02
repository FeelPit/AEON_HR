import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_session():
    """Тест создания сессии"""
    response = client.post("/session")
    assert response.status_code == 200
    assert "token" in response.json()

def test_session_flow():
    """Тест полного цикла сессии"""
    # Создаем сессию
    response = client.post("/session")
    token = response.json()["token"]
    
    # Добавляем ответ
    answer = {"question": "Test Q", "answer": "Test A", "type": "technical"}
    response = client.post(f"/session/{token}/answer", json=answer)
    assert response.status_code == 200
    
    # Завершаем сессию
    response = client.post(f"/session/{token}/complete")
    assert response.status_code == 200
    
    # Получаем результат
    response = client.get(f"/result/{token}")
    assert response.status_code == 200
    assert "score" in response.json()

def test_stats():
    """Тест статистики"""
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "sessions" in data
    assert "answers" in data 