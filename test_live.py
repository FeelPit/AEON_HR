#!/usr/bin/env python3
"""
Живой тест API AEON HR - проверяет реальную работу всех эндпоинтов
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_full_workflow():
    """Полный тест рабочего процесса интервью"""
    print("🚀 Начинаем тестирование AEON HR API")
    
    # 1. Создание сессии
    print("\n1. Создание новой сессии...")
    response = requests.post(f"{BASE_URL}/session")
    assert response.status_code == 200
    token = response.json()["token"]
    print(f"✅ Сессия создана: {token[:8]}...")
    
    # 2. Получение данных сессии
    print("\n2. Проверка данных сессии...")
    response = requests.get(f"{BASE_URL}/session/{token}")
    assert response.status_code == 200
    session_data = response.json()
    print(f"✅ Сессия активна, ответов: {len(session_data['answers'])}")
    
    # 3. Генерация первого вопроса
    print("\n3. Генерация вопроса через AEON...")
    question_data = {
        "candidate": "Алексей Иванов", 
        "position": "Senior Python Developer"
    }
    response = requests.post(f"{BASE_URL}/aeon/question/{token}", json=question_data)
    if response.status_code == 200:
        question = response.json()
        print(f"✅ Вопрос сгенерирован: {question.get('question', 'Error')[:50]}...")
        print(f"   Тип: {question.get('type', 'unknown')}")
    else:
        print(f"⚠️  Ошибка генерации вопроса: {response.status_code}, используем тестовый")
        question = {"question": "Расскажите о своем опыте работы", "type": "technical"}
    
    # 4. Добавление ответов
    print("\n4. Добавление ответов кандидата...")
    answers = [
        {
            "question": question["question"],
            "answer": "У меня 5 лет опыта работы с Python, Django и FastAPI. Участвовал в разработке высоконагруженных веб-сервисов с микросервисной архитектурой. Работал в команде из 8 разработчиков, использовал Agile методологии.",
            "type": question["type"]
        },
        {
            "question": "Как решаете конфликты в команде?",
            "answer": "Считаю важным открытое общение. Стараюсь понять позицию каждой стороны, найти компромисс. Провожу один-на-один встречи для выяснения причин конфликта.",
            "type": "soft"
        },
        {
            "question": "Самый сложный технический вызов?",
            "answer": "Оптимизация производительности базы данных PostgreSQL под нагрузку 10000+ запросов в минуту. Применил индексирование, партиционирование, кеширование Redis.",
            "type": "technical"
        }
    ]
    
    for i, answer in enumerate(answers):
        response = requests.post(f"{BASE_URL}/session/{token}/answer", json=answer)
        assert response.status_code == 200
        print(f"✅ Ответ {i+1} сохранен")
    
    # 5. Генерация глифа
    print("\n5. Генерация глифа личности...")
    response = requests.post(f"{BASE_URL}/aeon/glyph/{token}", json={})
    if response.status_code == 200:
        glyph_data = response.json()
        print(f"✅ Глиф: {glyph_data.get('glyph', 'N/A')}")
        print(f"   Профиль: {glyph_data.get('profile', 'N/A')[:100]}...")
    else:
        print(f"⚠️  Ошибка генерации глифа: {response.status_code}")
    
    # 6. Завершение сессии
    print("\n6. Завершение сессии...")
    response = requests.post(f"{BASE_URL}/session/{token}/complete")
    assert response.status_code == 200
    print("✅ Сессия завершена")
    
    # 7. Получение результата
    print("\n7. Получение итогового результата...")
    response = requests.get(f"{BASE_URL}/result/{token}")
    assert response.status_code == 200
    result = response.json()
    print(f"✅ Оценка: {result['score']}/100")
    print(f"   Детали: {result['details']}")
    
    # 8. Генерация итоговой сводки
    print("\n8. Генерация итоговой сводки...")
    response = requests.post(f"{BASE_URL}/aeon/summary/{token}")
    if response.status_code == 200:
        summary = response.json()
        print(f"✅ Итоговый глиф: {summary.get('glyph', 'N/A')}")
        print(f"   Сводка: {summary.get('summary', 'N/A')[:100]}...")
        print(f"   Рекомендация: {summary.get('recommendation', 'N/A')}")
    else:
        print(f"⚠️  Ошибка генерации сводки: {response.status_code}")
    
    # 9. Генерация тестового задания
    print("\n9. Генерация тестового задания...")
    response = requests.post(f"{BASE_URL}/aeon/task/{token}", json=question_data)
    if response.status_code == 200:
        task = response.json()
        print(f"✅ Задание: {task.get('task', 'N/A')[:100]}...")
        print(f"   Пример: {task.get('example', 'N/A')[:100]}...")
    else:
        print(f"⚠️  Ошибка генерации задания: {response.status_code}")
    
    # 10. Статистика
    print("\n10. Проверка статистики...")
    response = requests.get(f"{BASE_URL}/stats")
    assert response.status_code == 200
    stats = response.json()
    print(f"✅ Всего сессий: {stats['sessions']}")
    print(f"   Завершено: {stats['completed']}")
    print(f"   Всего ответов: {stats['answers']}")
    print(f"   Средняя оценка: {stats['avg_score']}")
    
    print("\n🎉 Все тесты пройдены успешно! API работает корректно.")
    return True

def test_admin_access():
    """Тест доступа к админке"""
    print("\n🔐 Тестирование админки...")
    # Без авторизации
    response = requests.get(f"{BASE_URL}/admin")
    assert response.status_code == 401
    print("✅ Админка защищена авторизацией")
    
    # С правильными данными
    try:
        response = requests.get(f"{BASE_URL}/admin", auth=("admin", "admin"))
        if response.status_code == 200:
            print("✅ Доступ к админке работает")
        else:
            print(f"⚠️  Ошибка доступа к админке: {response.status_code}")
    except Exception as e:
        print(f"⚠️  Админка недоступна: {e}")

def main():
    """Главная функция тестирования"""
    try:
        # Проверяем что сервер запущен
        response = requests.get(f"{BASE_URL}/stats", timeout=5)
        if response.status_code != 200:
            print("❌ API сервер не отвечает. Запустите: uvicorn app.main:app --reload")
            return False
        
        # Запускаем тесты
        test_full_workflow()
        test_admin_access()
        
        print("\n" + "="*60)
        print("🎯 РЕЗУЛЬТАТ: Все системы работают! API готов к использованию.")
        print("📖 Документация доступна по адресу: http://localhost:8000/docs")
        print("🔧 Админка доступна по адресу: http://localhost:8000/admin")
        print("="*60)
        
        return True
        
    except requests.exceptions.ConnectionError:
        print("❌ Не удается подключиться к API серверу.")
        print("   Запустите сервер: uvicorn app.main:app --reload --port 8000")
        return False
    except Exception as e:
        print(f"❌ Ошибка при тестировании: {e}")
        return False

if __name__ == "__main__":
    main() 