#!/usr/bin/env python3
"""
Тест NFT функционала AEON HR с реальными данными кандидата
"""

import requests
import json
import time
import uuid

BASE_URL = "https://aeon-hr-interview-c0238c9f48f7.herokuapp.com"

def test_nft_with_real_candidate():
    """Тестирует NFT функционал с реальными данными кандидата"""
    print("🚀 Тестирование NFT функционала с реальными данными кандидата")
    
    # 1. Создаем сессию
    print("\n1. Создание сессии...")
    response = requests.post(f"{BASE_URL}/session")
    assert response.status_code == 200
    token = response.json()["token"]
    print(f"✅ Сессия создана: {token[:8]}...")
    
    # 2. Добавляем тестовые ответы с реальными данными кандидата
    print("\n2. Добавление тестовых ответов...")
    test_answers = [
        {
            "question": "Расскажите о своем опыте работы с Python",
            "answer": "У меня 5 лет опыта работы с Python, Django и FastAPI. Участвовал в разработке высоконагруженных веб-сервисов с нагрузкой до 10000 запросов в секунду.",
            "type": "technical",
            "candidate": "Иван Иванов",
            "position": "Senior Python Developer"
        },
        {
            "question": "Как вы решаете конфликты в команде?",
            "answer": "Считаю важным открытое общение. Стараюсь понять позицию каждой стороны, найти компромисс и предложить конструктивное решение.",
            "type": "soft",
            "candidate": "Иван Иванов",
            "position": "Senior Python Developer"
        },
        {
            "question": "Самый сложный технический вызов?",
            "answer": "Оптимизация производительности базы данных PostgreSQL под нагрузку 10000+ запросов в минуту. Удалось улучшить производительность в 3 раза.",
            "type": "technical",
            "candidate": "Иван Иванов",
            "position": "Senior Python Developer"
        }
    ]
    
    for i, answer in enumerate(test_answers):
        response = requests.post(f"{BASE_URL}/session/{token}/answer", json=answer)
        assert response.status_code == 200
        print(f"✅ Ответ {i+1} сохранен")
    
    # 3. Завершаем сессию
    print("\n3. Завершение сессии...")
    response = requests.post(f"{BASE_URL}/session/{token}/complete")
    assert response.status_code == 200
    print("✅ Сессия завершена")
    
    # 4. Создаем NFT сертификат
    print("\n4. Создание NFT сертификата...")
    response = requests.post(f"{BASE_URL}/nft/certificate/{token}")
    
    if response.status_code == 200:
        result = response.json()
        print("✅ NFT сертификат создан!")
        print(f"   Изображение: {result.get('image_url', 'N/A')}")
        print(f"   Метаданные: {result.get('metadata_url', 'N/A')}")
        print(f"   IPFS Hash изображения: {result.get('image_ipfs_hash', 'N/A')}")
        print(f"   IPFS Hash метаданных: {result.get('metadata_ipfs_hash', 'N/A')}")
    else:
        print(f"❌ Ошибка создания NFT: {response.status_code}")
        print(f"   Ответ: {response.text}")
    
    # 5. Получаем информацию о сертификате
    print("\n5. Получение информации о сертификате...")
    response = requests.get(f"{BASE_URL}/nft/certificate/{token}")
    
    if response.status_code == 200:
        info = response.json()
        print("✅ Информация о сертификате:")
        print(f"   Кандидат: {info.get('candidate', 'N/A')}")
        print(f"   Позиция: {info.get('position', 'N/A')}")
        print(f"   Результат: {info.get('score', 'N/A')}/100")
        print(f"   Тип сознания: {info.get('consciousness_type', 'N/A')}")
        print(f"   Архетип: {info.get('archetype', 'N/A')}")
        print(f"   Глиф: {info.get('glyph', 'N/A')}")
        
        # Проверяем, используются ли реальные данные
        if info.get('candidate') == "Иван Иванов" and info.get('position') == "Senior Python Developer":
            print("✅ Используются реальные данные кандидата!")
        else:
            print("⚠️  Используются тестовые данные (ожидалось: Иван Иванов, Senior Python Developer)")
    else:
        print(f"❌ Ошибка получения информации: {response.status_code}")
    
    # 6. Скачиваем сертификат
    print("\n6. Скачивание сертификата...")
    response = requests.post(f"{BASE_URL}/nft/certificate/{token}/download")
    
    if response.status_code == 200:
        print("✅ Сертификат готов к скачиванию")
        print(f"   Размер файла: {len(response.content)} байт")
        print(f"   Content-Type: {response.headers.get('content-type', 'N/A')}")
        print(f"   Имя файла: {response.headers.get('content-disposition', 'N/A')}")
    else:
        print(f"❌ Ошибка скачивания: {response.status_code}")
    
    print("\n🎉 Тестирование NFT функционала с реальными данными завершено!")

if __name__ == "__main__":
    test_nft_with_real_candidate() 