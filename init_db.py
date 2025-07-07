#!/usr/bin/env python3
"""
Скрипт для инициализации базы данных AEON HR
Используется для создания таблиц при первом деплое на Heroku
"""

import asyncio
import os
import sys

# Добавляем текущую директорию в путь для импорта
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import engine
from app.sqlalchemy_models import Base
from sqlalchemy import text

async def init_database():
    """Инициализирует базу данных, создавая все таблицы"""
    try:
        print("Подключение к базе данных...")
        async with engine.begin() as conn:
            print("Создание таблиц...")
            await conn.run_sync(Base.metadata.create_all)
        print("✅ База данных успешно инициализирована!")
        print("Созданные таблицы:")
        for table_name in Base.metadata.tables.keys():
            print(f"  - {table_name}")
    except Exception as e:
        print(f"❌ Ошибка при инициализации базы данных: {e}")
        sys.exit(1)

async def check_database():
    """Проверяет подключение к базе данных"""
    try:
        print("Проверка подключения к базе данных...")
        async with engine.begin() as conn:
            result = await conn.execute(text("SELECT 1"))
            print("✅ Подключение к базе данных успешно!")
    except Exception as e:
        print(f"❌ Ошибка подключения к базе данных: {e}")
        print("Убедитесь, что:")
        print("  1. Переменная окружения ASYNC_DATABASE_URL настроена")
        print("  2. PostgreSQL сервер доступен")
        print("  3. Учетные данные корректны")
        sys.exit(1)

async def main():
    """Основная функция"""
    print("🚀 Инициализация базы данных AEON HR")
    print("=" * 50)
    
    # Проверяем подключение
    await check_database()
    
    # Инициализируем базу
    await init_database()
    
    print("=" * 50)
    print("🎉 Инициализация завершена успешно!")

if __name__ == "__main__":
    asyncio.run(main()) 