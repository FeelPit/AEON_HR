#!/usr/bin/env python3
"""
Тест отправки email в Heroku
"""

import os
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def test_smtp_connection():
    """Тестирует SMTP соединение"""
    print("🧪 Тестирование SMTP соединения...")
    
    # Получаем настройки
    username = os.getenv('MAIL_USERNAME')
    password = os.getenv('MAIL_PASSWORD')
    server = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    port = int(os.getenv('MAIL_PORT', '587'))
    
    print(f"📧 Сервер: {server}:{port}")
    print(f"👤 Пользователь: {username}")
    print(f"🔑 Пароль: {'*' * len(password) if password else 'НЕ УСТАНОВЛЕН'}")
    
    try:
        # Создаем SMTP соединение
        smtp = smtplib.SMTP(server, port)
        smtp.starttls()
        
        # Аутентификация
        smtp.login(username, password)
        print("✅ SMTP аутентификация успешна!")
        
        # Создаем тестовое письмо
        msg = MIMEMultipart()
        msg['From'] = username
        msg['To'] = username  # Отправляем себе
        msg['Subject'] = "🧪 Тест ÆON HR - Email работает!"
        
        body = """
        <html>
        <body>
            <h2>🎉 Поздравляем!</h2>
            <p>Email система ÆON HR работает корректно!</p>
            <p><strong>Время теста:</strong> {}</p>
            <p><strong>Сервер:</strong> {}</p>
        </body>
        </html>
        """.format(asyncio.get_event_loop().time(), server)
        
        msg.attach(MIMEText(body, 'html'))
        
        # Отправляем письмо
        smtp.send_message(msg)
        print("✅ Тестовое письмо отправлено!")
        
        smtp.quit()
        return True
        
    except Exception as e:
        print(f"❌ Ошибка SMTP: {e}")
        return False

if __name__ == "__main__":
    success = test_smtp_connection()
    exit(0 if success else 1) 