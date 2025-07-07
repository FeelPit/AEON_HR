#!/usr/bin/env python3
"""
Тест отправки email для ÆON HR
"""

import os
import asyncio
from app.email_service import send_invitation_email

async def test_email():
    """Тестирует отправку email"""
    print("🧪 Тестирование отправки email...")
    
    # Проверяем переменные окружения
    required_vars = ['MAIL_USERNAME', 'MAIL_PASSWORD', 'MAIL_FROM']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Отсутствуют переменные окружения: {', '.join(missing_vars)}")
        return False
    
    print(f"✅ MAIL_USERNAME: {os.getenv('MAIL_USERNAME')}")
    print(f"✅ MAIL_FROM: {os.getenv('MAIL_FROM')}")
    print(f"✅ MAIL_SERVER: {os.getenv('MAIL_SERVER', 'smtp.gmail.com')}")
    print(f"✅ MAIL_PORT: {os.getenv('MAIL_PORT', '587')}")
    
    try:
        # Пытаемся отправить тестовый email
        success = await send_invitation_email(
            candidate_email=os.getenv('MAIL_USERNAME'),  # Отправляем себе
            candidate_name="Тестовый Кандидат",
            position_title="Тестовая Позиция",
            test_url="https://example.com/test",
            expires_date="01.01.2025",
            hr_manager_name="Тестовый HR",
            company_name="Тестовая Компания"
        )
        
        if success:
            print("✅ Email успешно отправлен!")
            print("📧 Проверьте папку 'Входящие' и 'Спам'")
            return True
        else:
            print("❌ Ошибка отправки email")
            return False
            
    except Exception as e:
        print(f"❌ Исключение при отправке: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_email())
    exit(0 if result else 1) 