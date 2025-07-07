import os
import logging
from typing import Optional
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from pathlib import Path
from datetime import datetime

# Конфигурация email
conf = ConnectionConfig(
    MAIL_USERNAME=os.getenv("MAIL_USERNAME", "your-email@gmail.com"),
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD", "your-app-password"),
    MAIL_FROM=os.getenv("MAIL_FROM", "noreply@aeon-hr.com"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", "587")),
    MAIL_SERVER=os.getenv("MAIL_SERVER", "smtp.gmail.com"),
    MAIL_FROM_NAME=os.getenv("MAIL_FROM_NAME", "AEON HR"),
    MAIL_STARTTLS=True,
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True
)

fastmail = FastMail(conf)

def create_invitation_email_html(
    candidate_name: str,
    position_title: str,
    company_name: str,
    test_url: str,
    expires_date: str,
    hr_manager_name: str
) -> str:
    """Создает HTML шаблон для email приглашения"""
    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Приглашение на тестирование ÆON</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f4f4f4;
            }}
            .container {{
                background: white;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
                margin-bottom: 30px;
            }}
            .logo {{
                font-size: 2em;
                font-weight: bold;
                margin-bottom: 10px;
            }}
            .test-button {{
                display: inline-block;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 15px 30px;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin: 20px 0;
                box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
            }}
            .test-button:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
            }}
            .info-box {{
                background: #f8f9fa;
                border-left: 4px solid #667eea;
                padding: 15px;
                margin: 20px 0;
                border-radius: 0 5px 5px 0;
            }}
            .footer {{
                text-align: center;
                margin-top: 30px;
                padding-top: 20px;
                border-top: 1px solid #eee;
                color: #666;
                font-size: 0.9em;
            }}
            .highlight {{
                color: #667eea;
                font-weight: bold;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <div class="logo">🧠 ÆON HR</div>
                <p>Интеллектуальная система подбора персонала</p>
            </div>
            
            <h2>Здравствуйте, {candidate_name}!</h2>
            
            <p>Мы рады пригласить вас пройти уникальное тестирование <span class="highlight">ÆON</span> для позиции <strong>{position_title}</strong> в компании <strong>{company_name}</strong>.</p>
            
            <div class="info-box">
                <h3>🎯 Что такое ÆON?</h3>
                <p>ÆON - это инновационная система анализа личности, которая поможет нам лучше понять ваш профессиональный профиль и потенциал. Тест занимает 15-20 минут и включает в себя:</p>
                <ul>
                    <li>Анализ типа сознания (C1-C12)</li>
                    <li>Оценку soft skills</li>
                    <li>Определение поведенческого профиля</li>
                    <li>Генерацию персонального глифа</li>
                </ul>
            </div>
            
            <div style="text-align: center;">
                <a href="{test_url}" class="test-button">
                    🚀 Начать тестирование ÆON
                </a>
            </div>
            
            <div class="info-box">
                <h3>📋 Важная информация:</h3>
                <ul>
                    <li><strong>Срок действия:</strong> до {expires_date}</li>
                    <li><strong>Время прохождения:</strong> 15-20 минут</li>
                    <li><strong>Устройство:</strong> компьютер или планшет</li>
                    <li><strong>Интернет:</strong> стабильное соединение</li>
                </ul>
            </div>
            
            <p>Если у вас возникнут вопросы, не стесняйтесь обращаться к вашему HR-менеджеру <strong>{hr_manager_name}</strong>.</p>
            
            <p>Желаем удачи! 🍀</p>
            
            <div class="footer">
                <p>С уважением,<br>
                Команда <strong>ÆON HR</strong></p>
                <p>Это письмо отправлено автоматически. Пожалуйста, не отвечайте на него.</p>
            </div>
        </div>
    </body>
    </html>
    """

def create_reminder_email_html(
    candidate_name: str,
    position_title: str,
    test_url: str,
    days_left: int
) -> str:
    """Создает HTML шаблон для напоминания о тестировании"""
    return f"""
    <!DOCTYPE html>
    <html lang="ru">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Напоминание о тестировании ÆON</title>
        <style>
            body {{
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f4f4f4;
            }}
            .container {{
                background: white;
                border-radius: 10px;
                padding: 30px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }}
            .header {{
                background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
                color: white;
                padding: 20px;
                border-radius: 8px;
                text-align: center;
                margin-bottom: 30px;
            }}
            .test-button {{
                display: inline-block;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                padding: 15px 30px;
                text-decoration: none;
                border-radius: 25px;
                font-weight: bold;
                margin: 20px 0;
            }}
            .urgent {{
                background: #fff3cd;
                border: 1px solid #ffeaa7;
                padding: 15px;
                border-radius: 5px;
                margin: 20px 0;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>⏰ Напоминание о тестировании</h2>
            </div>
            
            <h3>Здравствуйте, {candidate_name}!</h3>
            
            <div class="urgent">
                <h4>🚨 Срочно!</h4>
                <p>До истечения срока тестирования ÆON для позиции <strong>{position_title}</strong> осталось всего <strong>{days_left} дней</strong>!</p>
            </div>
            
            <p>Не упустите возможность показать свои лучшие качества. Тестирование занимает всего 15-20 минут.</p>
            
            <div style="text-align: center;">
                <a href="{test_url}" class="test-button">
                    🚀 Пройти тестирование сейчас
                </a>
            </div>
            
            <p>Если у вас возникли технические проблемы, свяжитесь с нами немедленно.</p>
            
            <p>Удачи! 🍀</p>
        </div>
    </body>
    </html>
    """

async def send_invitation_email(
    candidate_email: str,
    candidate_name: str,
    position_title: str,
    test_url: str,
    expires_date: str,
    hr_manager_name: str,
    company_name: str = "Наша компания"
) -> bool:
    """Отправляет email с приглашением на тестирование"""
    try:
        html_content = create_invitation_email_html(
            candidate_name=candidate_name,
            position_title=position_title,
            company_name=company_name,
            test_url=test_url,
            expires_date=expires_date,
            hr_manager_name=hr_manager_name
        )
        message = MessageSchema(
            subject=f"🧠 Приглашение на тестирование ÆON - {position_title}",
            recipients=[candidate_email],
            body=html_content,
            subtype="html"
        )
        await fastmail.send_message(message)
        logging.info(f"Письмо успешно отправлено на {candidate_email}")
        return True
    except Exception as e:
        logging.error(f"Ошибка отправки email: {e}")
        return False

async def send_reminder_email(
    candidate_email: str,
    candidate_name: str,
    position_title: str,
    test_url: str,
    days_left: int
) -> bool:
    """Отправляет напоминание о тестировании"""
    try:
        html_content = create_reminder_email_html(
            candidate_name=candidate_name,
            position_title=position_title,
            test_url=test_url,
            days_left=days_left
        )
        message = MessageSchema(
            subject=f"⏰ Напоминание: тестирование ÆON истекает через {days_left} дней",
            recipients=[candidate_email],
            body=html_content,
            subtype="html"
        )
        await fastmail.send_message(message)
        logging.info(f"Напоминание успешно отправлено на {candidate_email}")
        return True
    except Exception as e:
        logging.error(f"Ошибка отправки напоминания: {e}")
        return False

async def send_test_completion_notification(
    hr_email: str,
    candidate_name: str,
    position_title: str,
    test_results: dict
) -> bool:
    """Отправляет уведомление HR о завершении теста"""
    try:
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .result {{ background: #f0f8ff; padding: 15px; border-radius: 5px; }}
            </style>
        </head>
        <body>
            <h3>✅ Тестирование завершено</h3>
            <p><strong>Кандидат:</strong> {candidate_name}</p>
            <p><strong>Позиция:</strong> {position_title}</p>
            <div class="result">
                <p><strong>Тип сознания:</strong> {test_results.get('consciousness_type', 'Не определен')}</p>
                <p><strong>Архетип:</strong> {test_results.get('archetype', 'Не определен')}</p>
                <p><strong>Балл:</strong> {test_results.get('score', 0)}/100</p>
            </div>
            <p>Просмотрите полный отчет в админке.</p>
        </body>
        </html>
        """
        message = MessageSchema(
            subject=f"✅ {candidate_name} завершил тестирование ÆON",
            recipients=[hr_email],
            body=html_content,
            subtype="html"
        )
        await fastmail.send_message(message)
        logging.info(f"Уведомление HR успешно отправлено на {hr_email}")
        return True
    except Exception as e:
        logging.error(f"Ошибка отправки уведомления HR: {e}")
        return False 