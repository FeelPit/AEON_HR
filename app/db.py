import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine.url import make_url
from app.db_models import Base

# Получаем DATABASE_URL из переменных окружения (Heroku)
DATABASE_URL = os.getenv("DATABASE_URL")
if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
    # Heroku выдает postgres://, SQLAlchemy требует postgresql+asyncpg://
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

# Создаем асинхронный движок
engine = create_async_engine(DATABASE_URL, echo=False, future=True)

# Создаем асинхронную сессию
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False
)

async def init_db():
    """Создает все таблицы в базе данных (если их нет)"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all) 