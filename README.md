# AEON HR - Система управления кандидатами

Система для HR-менеджеров по управлению кандидатами, приглашениями, позициями и проведению психологических тестов.

## 🚀 Основные возможности

- **Управление кандидатами**: создание, отслеживание статуса, детальные отчеты
- **Приглашения**: отправка email приглашений на тестирование
- **Позиции**: управление вакансиями и требованиями
- **Психологические тесты**: проведение тестов на определение типа сознания
- **Аналитика**: статистика и отчеты по кандидатам
- **Аудит**: логирование всех действий HR-менеджеров

## 🛠 Технологии

- **Backend**: FastAPI (Python)
- **База данных**: PostgreSQL с SQLAlchemy
- **Email**: SMTP через Gmail
- **Frontend**: HTML шаблоны с Jinja2
- **Деплой**: Heroku

## 📋 Требования

- Python 3.9+
- PostgreSQL
- Gmail аккаунт для отправки email

## 🔧 Установка и запуск

### Локальная разработка

1. **Клонируйте репозиторий**
git clone <repository-url>
cd AEON_HR

2. **Создайте виртуальное окружение**
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows

3. **Установите зависимости**
pip install -r requirements.txt

4. **Настройте переменные окружения**
Создайте файл `.env` в корне проекта:
DATABASE_URL=postgresql+asyncpg://user:password@localhost/aeon_hr
MAIL_USERNAME=your-email@gmail.com
MAIL_PASSWORD=your-app-password
MAIL_FROM=your-email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com
MAIL_TLS=True
MAIL_SSL=False
SECRET_KEY=your-secret-key-here
ADMIN_LOGIN=your-admin-login  # Use a secure admin login
ADMIN_PASSWORD=your-admin-password  # Use a secure admin password
# Note: Replace 'your-admin-login' and 'your-admin-password' with secure values and do not use 'admin' as default.

5. **Инициализируйте базу данных**
python init_db.py

6. **Запустите приложение**
uvicorn app.main:app --reload

Приложение будет доступно по адресу: http://localhost:8000

### Деплой на Heroku

Подробные инструкции по деплою на Heroku смотрите в файле [DEPLOYMENT.md](DEPLOYMENT.md).

## 📁 Структура проекта

AEON_HR/
├── app/
│   ├── __init__.py
│   ├── main.py              # Точка входа приложения
│   ├── api.py               # Основные API endpoints
│   ├── admin_api.py         # API для админки
│   ├── database.py          # Настройка подключения к БД
│   ├── sqlalchemy_models.py # SQLAlchemy модели
│   ├── crud.py              # CRUD операции
│   ├── models.py            # Pydantic модели
│   └── schemas.py           # Схемы данных
├── templates/               # HTML шаблоны
├── tests/                   # Тесты
├── requirements.txt         # Python зависимости
├── Procfile                # Конфигурация Heroku
├── runtime.txt             # Версия Python
├── init_db.py              # Скрипт инициализации БД
└── DEPLOYMENT.md           # Инструкции по деплою

## 🔐 Аутентификация

Админка защищена базовой HTTP аутентификацией. По умолчанию:
- Логин: `admin`
- Пароль: `admin`

Настройте переменные окружения `ADMIN_LOGIN` и `ADMIN_PASSWORD` для продакшена.

## 📊 База данных

Система использует PostgreSQL с следующими основными таблицами:

- **hr_managers** - HR менеджеры
- **positions** - вакансии
- **invitations** - приглашения на тестирование
- **candidates** - кандидаты
- **test_sessions** - сессии тестирования
- **audit_log** - журнал аудита

## 📧 Настройка email

Для отправки приглашений настройте Gmail:

1. Включите 2FA в Google аккаунте
2. Создайте App Password
3. Настройте переменные окружения MAIL_*

## 🧪 Тестирование

# Запуск тестов
pytest

# Запуск с покрытием
pytest --cov=app

## 🔄 Миграция с SQLite на PostgreSQL

Проект был мигрирован с локального SQLite на PostgreSQL для стабильной работы на Heroku:

### Изменения:
- Заменен SQLite на PostgreSQL с SQLAlchemy
- Добавлены асинхронные CRUD операции
- Созданы SQLAlchemy модели
- Обновлены API endpoints для работы с асинхронной БД
- Добавлена автоматическая инициализация БД при старте

### Преимущества:
- ✅ Постоянное хранение данных на Heroku
- ✅ Лучшая производительность
- ✅ Поддержка транзакций
- ✅ Масштабируемость

## 🤝 Вклад в проект

1. Форкните репозиторий
2. Создайте ветку для новой функции
3. Внесите изменения
4. Добавьте тесты
5. Создайте Pull Request

## 📝 Лицензия

MIT License

## 🆘 Поддержка

При возникновении проблем:
1. Проверьте логи: `heroku logs --tail`
2. Убедитесь в корректности переменных окружения
3. Проверьте подключение к базе данных
4. Создайте Issue в репозитории