# Инструкции по деплою AEON HR на Heroku

## Предварительные требования

1. Установленный Heroku CLI
2. Git репозиторий с кодом
3. Аккаунт на Heroku

## Шаг 1: Создание приложения на Heroku

```bash
# Создаем новое приложение
heroku create your-aeon-hr-app-name

# Или используем существующее приложение
heroku git:remote -a your-aeon-hr-app-name
```

## Шаг 2: Добавление PostgreSQL базы данных

```bash
# Добавляем PostgreSQL addon (бесплатный план)
heroku addons:create heroku-postgresql:mini

# Проверяем URL базы данных
heroku config:get DATABASE_URL
```

## Шаг 3: Настройка переменных окружения

```bash
# Настройка SMTP для отправки email
heroku config:set MAIL_USERNAME=your-email@gmail.com
heroku config:set MAIL_PASSWORD=your-app-password
heroku config:set MAIL_FROM=your-email@gmail.com
heroku config:set MAIL_PORT=587
heroku config:set MAIL_SERVER=smtp.gmail.com
heroku config:set MAIL_TLS=True
heroku config:set MAIL_SSL=False

# Настройка секретного ключа
heroku config:set SECRET_KEY=your-secret-key-here

# Настройка домена для ссылок
heroku config:set BASE_URL=https://your-aeon-hr-app-name.herokuapp.com
```

## Шаг 4: Деплой приложения

```bash
# Добавляем все файлы в git
git add .

# Коммитим изменения
git commit -m "Initial deployment with PostgreSQL"

# Деплоим на Heroku
git push heroku main
```

## Шаг 5: Инициализация базы данных

После первого деплоя нужно создать таблицы в базе данных:

```bash
# Запускаем Python shell на Heroku
heroku run python

# В Python shell выполняем:
from app.database import engine
from app.sqlalchemy_models import Base
import asyncio

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("База данных инициализирована")

asyncio.run(init_db())
exit()
```

## Шаг 6: Проверка работы приложения

```bash
# Открываем приложение в браузере
heroku open

# Проверяем логи
heroku logs --tail
```

## Структура файлов для деплоя

Убедитесь, что у вас есть следующие файлы:

- `Procfile` - указывает Heroku как запускать приложение
- `requirements.txt` - список Python зависимостей
- `runtime.txt` - версия Python
- `app/` - папка с кодом приложения
- `templates/` - HTML шаблоны

## Возможные проблемы и решения

### 1. Ошибка подключения к базе данных
```bash
# Проверьте URL базы данных
heroku config:get DATABASE_URL

# Убедитесь, что PostgreSQL addon активен
heroku addons
```

### 2. Ошибки с зависимостями
```bash
# Обновите requirements.txt
pip freeze > requirements.txt
git add requirements.txt
git commit -m "Update dependencies"
git push heroku main
```

### 3. Проблемы с SMTP
- Убедитесь, что используете App Password для Gmail
- Проверьте настройки 2FA в Google аккаунте
- Проверьте переменные окружения MAIL_*

### 4. Ошибки миграции базы данных
```bash
# Сбросить базу данных (осторожно - удалит все данные)
heroku pg:reset DATABASE_URL

# Пересоздать таблицы
heroku run python -c "
from app.database import engine
from app.sqlalchemy_models import Base
import asyncio

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print('База данных инициализирована')

asyncio.run(init_db())
"
```

## Мониторинг и поддержка

### Просмотр логов
```bash
# Все логи
heroku logs

# Логи в реальном времени
heroku logs --tail

# Логи за последние 100 строк
heroku logs -n 100
```

### Мониторинг базы данных
```bash
# Подключение к базе данных
heroku pg:psql

# Статистика базы данных
heroku pg:info
```

### Обновление приложения
```bash
# После внесения изменений
git add .
git commit -m "Update description"
git push heroku main
```

## Безопасность

1. Никогда не коммитьте секретные ключи в git
2. Используйте переменные окружения для конфиденциальных данных
3. Регулярно обновляйте зависимости
4. Мониторьте логи на предмет подозрительной активности

## Масштабирование

Для увеличения производительности:

```bash
# Увеличить количество dynos
heroku ps:scale web=2

# Обновить план PostgreSQL
heroku addons:upgrade heroku-postgresql:basic
``` 