import os
import sqlite3
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
import json

# Путь к базе данных
DATABASE_PATH = os.getenv("DATABASE_PATH", "/app/data/aeon_hr.db")

def get_db_connection():
    """Создает соединение с базой данных"""
    # Создаем папку если не существует
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # Позволяет обращаться к колонкам по имени
    return conn

def init_database():
    """Инициализирует базу данных"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Создаем таблицы
    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS hr_managers (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            department TEXT NOT NULL,
            created_at TIMESTAMP NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS positions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            department TEXT NOT NULL,
            description TEXT,
            requirements TEXT,
            created_at TIMESTAMP NOT NULL
        );
        
        CREATE TABLE IF NOT EXISTS invitations (
            id TEXT PRIMARY KEY,
            candidate_email TEXT NOT NULL,
            candidate_name TEXT,
            position_id TEXT NOT NULL,
            hr_manager_id TEXT NOT NULL,
            token TEXT UNIQUE NOT NULL,
            status TEXT NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            created_at TIMESTAMP NOT NULL,
            sent_via TEXT NOT NULL,
            telegram_username TEXT,
            FOREIGN KEY (position_id) REFERENCES positions (id),
            FOREIGN KEY (hr_manager_id) REFERENCES hr_managers (id)
        );
        
        CREATE TABLE IF NOT EXISTS candidates (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            position_id TEXT NOT NULL,
            invitation_id TEXT NOT NULL,
            status TEXT NOT NULL,
            invited_at TIMESTAMP NOT NULL,
            consciousness_type TEXT,
            archetype TEXT,
            score INTEGER,
            glyph TEXT,
            test_duration INTEGER,
            test_completed_at TIMESTAMP,
            soft_skills TEXT,
            behavioral_profile TEXT,
            hr_notes TEXT,
            FOREIGN KEY (position_id) REFERENCES positions (id),
            FOREIGN KEY (invitation_id) REFERENCES invitations (id)
        );
        
        CREATE TABLE IF NOT EXISTS audit_log (
            id TEXT PRIMARY KEY,
            hr_manager_id TEXT NOT NULL,
            action TEXT NOT NULL,
            target_type TEXT NOT NULL,
            target_id TEXT NOT NULL,
            details TEXT,
            timestamp TIMESTAMP NOT NULL
        );
    """)
    
    conn.commit()
    conn.close()

def dict_to_json(data: Dict) -> str:
    """Конвертирует словарь в JSON строку"""
    return json.dumps(data, ensure_ascii=False, default=str)

def json_to_dict(data: str) -> Dict:
    """Конвертирует JSON строку в словарь"""
    if not data:
        return {}
    try:
        return json.loads(data)
    except:
        return {}

# Инициализируем базу при импорте
init_database() 