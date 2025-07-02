import pytest
from fastapi.testclient import TestClient
from app.main import app
import json

client = TestClient(app)

def mock_openai(monkeypatch, response_content):
    """Мокаем OpenAI API"""
    class MockResponse:
        def raise_for_status(self):
            pass
        def json(self):
            return {"choices": [{"message": {"content": response_content}}]}
    
    class MockAsyncClient:
        async def __aenter__(self):
            return self
        async def __aexit__(self, exc_type, exc, tb):
            pass
        async def post(self, *args, **kwargs):
            return MockResponse()
    
    monkeypatch.setattr("httpx.AsyncClient", MockAsyncClient)

def test_aeon_question(monkeypatch):
    """Тест генерации вопроса через AEON"""
    mock_openai(monkeypatch, '{"question": "Какие технологии вы используете?", "type": "technical"}')
    
    # Создаем сессию
    response = client.post("/session")
    token = response.json()["token"]
    
    # Тестируем генерацию вопроса
    payload = {
        "candidate": "Алексей",
        "position": "Senior Developer"
    }
    
    response = client.post(f"/aeon/question/{token}", json=payload)
    assert response.status_code == 200
    data = response.json()
    print(f"Вопрос: {data}")

def test_aeon_glyph(monkeypatch):
    """Тест генерации глифа"""
    mock_openai(monkeypatch, '{"glyph": "🧠 Аналитик", "profile": "Аналитический ум"}')
    
    response = client.post("/session")
    token = response.json()["token"]
    
    # Добавляем ответ
    client.post(f"/session/{token}/answer", json={
        "question": "Опыт", 
        "answer": "5 лет Python разработки", 
        "type": "technical"
    })
    
    response = client.post(f"/aeon/glyph/{token}", json={})
    assert response.status_code == 200
    data = response.json()
    print(f"Глиф: {data}")

def test_aeon_summary(monkeypatch):
    """Тест генерации сводки"""
    mock_openai(monkeypatch, '{"glyph": "⚡ Динамик", "summary": "Хороший кандидат", "recommendation": "Рекомендуется"}')
    
    response = client.post("/session")
    token = response.json()["token"]
    
    # Добавляем ответ
    client.post(f"/session/{token}/answer", json={
        "question": "Проект", 
        "answer": "Большой опыт", 
        "type": "technical"
    })
    
    response = client.post(f"/aeon/summary/{token}")
    assert response.status_code == 200
    data = response.json()
    print(f"Сводка: {data}")

def test_aeon_task(monkeypatch):
    """Тест генерации задания"""
    mock_openai(monkeypatch, '{"task": "Создать API", "example": "FastAPI пример"}')
    
    response = client.post("/session")
    token = response.json()["token"]
    
    payload = {"candidate": "Мария", "position": "Backend Developer"}
    response = client.post(f"/aeon/task/{token}", json=payload)
    assert response.status_code == 200
    data = response.json()
    print(f"Задание: {data}")

def test_complete_interview_cycle():
    """Полный цикл интервью"""
    # 1. Создаем сессию
    response = client.post("/session")
    token = response.json()["token"]
    print(f"Создана сессия: {token}")
    
    # 2. Добавляем ответы
    answers = [
        {"question": "Опыт работы", "answer": "Работаю Python разработчиком 3 года, участвовал в создании высоконагруженного веб-сервиса", "type": "technical"},
        {"question": "Командная работа", "answer": "Руководил командой из 4 разработчиков, использовали Agile методологию", "type": "soft"},
        {"question": "Сложности", "answer": "Самой сложной задачей была оптимизация производительности базы данных под высокую нагрузку", "type": "technical"}
    ]
    
    for answer in answers:
        response = client.post(f"/session/{token}/answer", json=answer)
        assert response.status_code == 200
        print(f"Добавлен ответ: {answer['question']}")
    
    # 3. Завершаем сессию
    response = client.post(f"/session/{token}/complete")
    assert response.status_code == 200
    print("Сессия завершена")
    
    # 4. Получаем результат
    response = client.get(f"/result/{token}")
    assert response.status_code == 200
    result = response.json()
    print(f"Результат: Оценка {result['score']}/100, {result['details']}")
    
    # 5. Проверяем статистику
    response = client.get("/stats")
    stats = response.json()
    print(f"Статистика: {stats['sessions']} сессий, {stats['completed']} завершено, средняя оценка {stats['avg_score']}")

if __name__ == "__main__":
    # Запуск тестов напрямую
    test_complete_interview_cycle()
    print("✅ Все базовые тесты прошли успешно!") 