#!/usr/bin/env python3
"""
Скрипт для создания тестовых данных в базе данных AEON HR
"""

import asyncio
import os
import sys

# Добавляем текущую директорию в путь для импорта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import AsyncSessionLocal
from app.crud import create_hr_manager, create_position

async def create_test_data():
    """Создает тестовые данные в базе"""
    print("🚀 Создание тестовых данных...")
    
    async with AsyncSessionLocal() as db:
        try:
            # Создаем HR менеджера
            hr_manager = await create_hr_manager(
                db=db,
                name='Admin User',
                email='admin',
                department='HR'
            )
            print(f"✅ Создан HR менеджер: {hr_manager.name}")
            
            # Создаем позиции
            positions = [
                ('Python Developer', 'IT', 'Разработка на Python', 'Опыт работы с FastAPI, PostgreSQL'),
                ('Frontend Developer', 'IT', 'Разработка фронтенда', 'React, TypeScript, HTML/CSS'),
                ('HR Manager', 'HR', 'Управление персоналом', 'Опыт в HR, коммуникабельность'),
                ('Product Manager', 'Product', 'Управление продуктом', 'Аналитика, управление проектами'),
                ('QA Engineer', 'IT', 'Тестирование', 'Автоматизация тестирования, Selenium'),
                ('DevOps Engineer', 'IT', 'DevOps практики', 'Docker, Kubernetes, CI/CD'),
                ('Data Scientist', 'Analytics', 'Анализ данных', 'Python, ML, статистика'),
                ('UI/UX Designer', 'Design', 'Дизайн интерфейсов', 'Figma, Adobe Creative Suite')
            ]
            
            for title, dept, desc, req in positions:
                position = await create_position(
                    db=db,
                    title=title,
                    department=dept,
                    description=desc,
                    requirements=req
                )
                print(f"✅ Создана позиция: {position.title}")
            
            print("🎉 Тестовые данные успешно созданы!")
            
        except Exception as e:
            print(f"❌ Ошибка при создании данных: {e}")

if __name__ == "__main__":
    asyncio.run(create_test_data()) 