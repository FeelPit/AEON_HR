#!/usr/bin/env python3
"""
Скрипт для обновления схемы базы данных
Добавляет колонки candidate и position в таблицу test_sessions
"""

import asyncio
import os
from sqlalchemy import text
from app.database import AsyncSessionLocal

async def update_database_schema():
    """Обновляет схему базы данных"""
    async with AsyncSessionLocal() as db:
        try:
            # Добавляем колонку candidate
            await db.execute(text("""
                ALTER TABLE test_sessions 
                ADD COLUMN IF NOT EXISTS candidate VARCHAR
            """))
            
            # Добавляем колонку position
            await db.execute(text("""
                ALTER TABLE test_sessions 
                ADD COLUMN IF NOT EXISTS position VARCHAR
            """))
            
            await db.commit()
            print("✅ Схема базы данных успешно обновлена")
            print("   Добавлены колонки: candidate, position")
            
        except Exception as e:
            print(f"❌ Ошибка обновления схемы: {e}")
            await db.rollback()

if __name__ == "__main__":
    asyncio.run(update_database_schema()) 