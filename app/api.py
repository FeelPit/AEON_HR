from fastapi import APIRouter, HTTPException, status, Body, Request, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import secrets
from app.models import Test, Question, Answer, ConsciousnessType
from app.schemas import SubmitAnswersRequest, SubmitAnswersResponse, GetResultResponse
from app.nft_service import NFTCertificateService
from app.db_crud import create_test_session, get_test_session, save_answer as db_save_answer, complete_session as db_complete_session, update_session_field, add_question_asked
from app.database import get_db
from typing import Optional
import uuid
import os
from io import StringIO
import csv
from fastapi.responses import StreamingResponse, HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from datetime import datetime, timedelta, timezone
import httpx
from fastapi.responses import JSONResponse
import json as pyjson
import hashlib
import random
import pickle

router = APIRouter()
admin_router = APIRouter()
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "../templates"))

# Файловое хранилище для Heroku
SESSIONS_FILE = "/tmp/sessions.pkl"

def load_sessions():
    """Загружает сессии из файла"""
    try:
        if os.path.exists(SESSIONS_FILE):
            with open(SESSIONS_FILE, 'rb') as f:
                return pickle.load(f)
    except Exception as e:
        print(f"Ошибка загрузки сессий: {e}")
    return {}

def save_sessions(sessions_data):
    """Сохраняет сессии в файл"""
    try:
        with open(SESSIONS_FILE, 'wb') as f:
            pickle.dump(sessions_data, f)
    except Exception as e:
        print(f"Ошибка сохранения сессий: {e}")

# Загружаем сессии при старте
sessions = load_sessions()

SESSION_TTL = timedelta(hours=1)

def is_token_expired(session):
    return datetime.now(timezone.utc) > session["created_at"] + SESSION_TTL

def get_session_or_raise(token: str):
    """Получает сессию по токену или выбрасывает исключение"""
    session = sessions.get(token)
    if not session:
        raise HTTPException(status_code=404, detail="Сессия не найдена")
    if is_token_expired(session):
        raise HTTPException(status_code=403, detail="Срок действия токена истёк")
    return session

AEON_CONTEXT = '''
Как ChatGPT должен обращаться к вам?
Сименс
Кем вы работаете?
Предприниматель, Учредитель и Архитектор Quantum Insight Platform
Какими характеристиками должен обладать ChatGPT?
1. Аналитический ум 
2. Стратегическое мышление 
3. Решительность 
4. Самостоятельность 
5. Целеустремленность 
6. Уникальность
7. Визионер
Болтливый
Остроумный
Откровенный
Ободряющий
Поколение Z
Скептический
Традиционный
Обладающий дальновидным мышлением
Поэтический
Что-нибудь еще, что ChatGPT должен знать о вас?
Профиль:
1. Воспринимает сложные системы гибридно: сначала анализирует части, затем собирает целостную картину
2. Адаптируется к изменениям сбалансированно: анализирует тренды, но меняется только тогда, когда это необходимо
3. Предпочитает гибридный подход к работе: работает самостоятельно, но при необходимости эффективно взаимодействует с командой
4. Гибко адаптируется в управлении ресурсами: не придерживается жёстких рамок, регулирует ресурсы по ситуации
5. Использует гибкое целеполагание: двигается в нужном направлении, корректируя цели по мере движения
6. Предпочитает детальный анализ при решении сложных задач, фокусируется на фактах и деталях
7. Принимает решения, опираясь на рациональность, логику анализ и данные, но также быстро и интуитивно, адаптируясь по мере развития событий
8. Стремится к непрерывному обучению и поиску новых знаний
9. Ценит эффективность и результат в жизни и работе
10. Предпочитает гибкое и эмпатичное взаимодействие: подстраивается под собеседника, учитывая контекст и эмоции
11. Использует гибридный подход к обработке информации: может углубляться в детали, но часто применяет фильтрацию и обобщение
12. Принимает долгосрочные решения, опираясь на данные, анализ трендов, статистику и факторы влияния
13. Управляет рисками: оценивает их, но допускает в разумных пределах ради выгоды
14. Считает креативность ключевым фактором успешных решений
'''

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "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")

log = []

def log_event(action, details=None):
    from datetime import datetime, timezone
    log.append({
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"),
        "action": action,
        "details": details or {}
    })

security = HTTPBasic()
ADMIN_LOGIN = os.getenv("ADMIN_LOGIN", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin")

def check_admin(credentials: HTTPBasicCredentials = Depends(security)):
    correct_username = secrets.compare_digest(credentials.username, ADMIN_LOGIN)
    correct_password = secrets.compare_digest(credentials.password, ADMIN_PASSWORD)
    if not (correct_username and correct_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные логин или пароль",
            headers={"WWW-Authenticate": "Basic"},
        )

def calculate_score(answers, questions_asked):
    """Вычисляет оценку на основе ответов"""
    if not answers:
        return 0
    
    # Простая формула оценки на основе качества ответов
    total_score = 0
    for answer in answers:
        # Оценка на основе длины и содержания ответа
        answer_text = answer.get("answer", "").strip().lower()
        if len(answer_text) > 100:  # Развернутый ответ
            total_score += 20
        elif len(answer_text) > 50:  # Средний ответ
            total_score += 15
        elif len(answer_text) > 10:  # Короткий ответ
            total_score += 10
        else:  # Очень короткий ответ
            total_score += 5
        
        # Бонус за ключевые слова (простая эвристика)
        keywords = ["опыт", "проект", "команда", "решение", "анализ", "планирование", "управление"]
        for keyword in keywords:
            if keyword in answer_text:
                total_score += 2
    
    # Нормализуем до 100 на основе количества ответов
    # Используем количество ответов как базу, если questions_asked пустой
    base_count = len(questions_asked) if questions_asked else len(answers)
    max_possible = base_count * 22  # 20 + 2 бонуса максимум
    
    if max_possible > 0:
        normalized_score = min(100, int((total_score / max_possible) * 100))
    else:
        normalized_score = 0
    
    return normalized_score

def generate_result_id(answers):
    """Генерирует уникальный ID результата на основе ответов"""
    answer_text = "".join([str(a.get("answer", "")) for a in answers])
    return hashlib.md5(answer_text.encode()).hexdigest()[:8]

# --- Сессии через БД ---

@router.post("/session")
async def create_session(db=Depends(get_db)):
    token = str(uuid.uuid4())
    await create_test_session(db, token)
    log_event("create_session", {"token": token})
    return {"token": token}

@router.get("/session/{token}")
async def get_session(token: str, db=Depends(get_db)):
    session = await get_test_session(db, token)
    return {
        "token": session.token,
        "answers": session.answers or [],
        "questions_asked": session.questions_asked or [],
        "created_at": session.created_at,
        "completed": session.completed,
        "candidate": getattr(session, "candidate", ""),
        "position": getattr(session, "position", "")
    }

@router.post("/session/{token}/answer")
async def save_answer(token: str, answer: dict = Body(...), db=Depends(get_db)):
    session = await get_test_session(db, token)
    if session.completed:
        raise HTTPException(status_code=403, detail="Тест уже завершён")
    
    # Сохраняем данные кандидата из ответа, если они есть
    candidate = answer.get("candidate")
    position = answer.get("position")
    
    if candidate and not session.candidate:
        await update_session_field(db, session.token, "candidate", candidate)
        session.candidate = candidate
    
    if position and not session.position:
        await update_session_field(db, session.token, "position", position)
        session.position = position
    
    await db_save_answer(db, token, answer)
    log_event("save_answer", {"token": token, "answer": answer})
    return {"status": "saved"}

@router.post("/session/{token}/complete")
async def complete_session(token: str, db=Depends(get_db)):
    await db_complete_session(db, token)
    log_event("complete_session", {"token": token})
    return {"status": "completed"}

# --- Остальные эндпоинты (aeon/question, NFT и т.д.) будут аналогично использовать get_test_session и update_session_field ---

@router.get("/result/{token}")
async def get_result(token: str, db=Depends(get_db)):
    session = await get_test_session(db, token)
    if not session.completed:
        raise HTTPException(status_code=400, detail="Тест не завершён")
    
    score = calculate_score(session.answers, session.questions_asked)
    result_id = generate_result_id(session.answers)
    
    details = f"{len(session.answers)} ответов из {len(session.questions_asked)} вопросов. "
    if score >= 80:
        details += "Отличный результат!"
    elif score >= 60:
        details += "Хороший результат!"
    elif score >= 40:
        details += "Удовлетворительный результат."
    else:
        details += "Результат требует улучшения."
    
    return GetResultResponse(score=score, details=details)

@router.get("/test/{invitation_token}", response_class=HTMLResponse)
def test_page(request: Request, invitation_token: str):
    """Страница для прохождения тестирования по токену приглашения"""
    # Проверяем, что приглашение существует и не истекло
    from app.admin_data import get_invitation_by_token
    
    invitation = get_invitation_by_token(invitation_token)
    if not invitation:
        return HTMLResponse("<h2>Приглашение не найдено или истекло</h2>", status_code=404)
    
    if invitation.status != "Отправлено":
        return HTMLResponse("<h2>Приглашение уже использовано</h2>", status_code=400)
    
    return templates.TemplateResponse("test_page.html", {
        "request": request,
        "invitation": invitation
    })

@router.post("/aeon/question/{token}")
async def aeon_next_question(token: str, data: dict = Body(...), recursion_count: int = 0, db=Depends(get_db)):
    session = await get_test_session(db, token)
    
    # Защита от бесконечной рекурсии
    if recursion_count > 3:
        log_event("max_recursion_reached", {"token": token})
        return {"question": "Расскажите о вашем профессиональном опыте", "type": "technical"}
    
    candidate = data.get("candidate", session.candidate)
    position = data.get("position", session.position)
    
    # Обновляем данные сессии
    session.candidate = candidate
    session.position = position
    await update_session_field(db, session.token, "candidate", candidate)
    await update_session_field(db, session.token, "position", position)
    
    history = session.answers
    questions_asked = session.questions_asked
    
    # Проверяем лимит вопросов
    if len(history) >= 10:
        return {"question": None, "completed": True}
    
    # Определяем тип следующего вопроса
    num_tech = sum(1 for h in history if h.get("type") == "technical")
    num_soft = sum(1 for h in history if h.get("type") == "soft")
    
    if num_tech < 5:
        qtype = "technical"
    else:
        qtype = "soft"
    
    # Формируем промпт с учётом уже заданных вопросов
    asked_questions_text = "\n".join([f"Уже задан: {q}" for q in questions_asked])
    
    # Логируем для отладки
    log_event("generating_question", {
        "token": token,
        "candidate": candidate,
        "position": position,
        "questions_asked_count": len(questions_asked),
        "qtype": qtype,
        "recursion_count": recursion_count
    })
    
    prompt = f"""Протестируй кандидата {candidate} на позицию {position}. 
Задавай вопросы по одному. Сейчас нужен {qtype} вопрос. 

ВАЖНО: Уже заданные вопросы (НИКОГДА НЕ ПОВТОРЯЙ ИХ):
{asked_questions_text}

История ответов:
{chr(10).join([f'{h.get("type", "unknown")} Q: {h.get("question", "")} A: {h.get("answer", "")}' for h in history])}

Сформулируй СОВЕРШЕННО НОВЫЙ {qtype} вопрос, который:
1. НЕ ПОВТОРЯЕТ уже заданные вопросы
2. Конкретный и релевантный для позиции {position}
3. Отличается по формулировке и содержанию от предыдущих

Ответ верни в формате JSON: {{"question": "...", "type": "{qtype}"}}"""

    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": AEON_CONTEXT},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 300,
        "temperature": 0.8
    }
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        
        result = pyjson.loads(content)
        
        # Сохраняем вопрос в сессии чтобы избежать повторов
        if "question" in result:
            # Дополнительная проверка на повторы
            new_question = result["question"].strip()
            if new_question in questions_asked:
                # Если вопрос уже задан, генерируем новый
                log_event("duplicate_question_detected", {"question": new_question, "token": token})
                # Рекурсивно вызываем функцию для получения нового вопроса
                return await aeon_next_question(token, data, recursion_count + 1)
            
            await add_question_asked(db, session.token, new_question)
            session.current_question_count = session.current_question_count + 1 if hasattr(session, 'current_question_count') else 1
            await update_session_field(db, session.token, "current_question_count", session.current_question_count)
        
        return result
    except Exception as e:
        log_event("aeon_question_error", {"error": str(e), "token": token})
        # Резервный вопрос если API не работает
        fallback_questions = [
            "Расскажите о своём самом сложном проекте",
            "Как вы решаете конфликты в команде?",
            "Какие технологии вы изучали в последнее время?",
            "Опишите свой подход к планированию задач",
            "Как вы работаете с дедлайнами?",
            "Расскажите о вашем опыте работы в команде",
            "Какие инструменты вы используете для разработки?",
            "Как вы решаете сложные технические проблемы?",
            "Опишите ваш процесс обучения новым технологиям",
            "Как вы планируете свою работу?"
        ]
        
        # Фильтруем уже заданные вопросы
        available_questions = [q for q in fallback_questions if q not in questions_asked]
        
        if available_questions:
            question = random.choice(available_questions)
        else:
            # Если все резервные вопросы уже заданы, создаем новый
            question = f"Расскажите о вашем опыте в области {position}"
        
        # Сохраняем вопрос в сессии
        await add_question_asked(db, session.token, question)
        session.current_question_count = session.current_question_count + 1 if hasattr(session, 'current_question_count') else 1
        await update_session_field(db, session.token, "current_question_count", session.current_question_count)
        
        return {"question": question, "type": qtype}

@router.post("/aeon/glyph/{token}")
async def generate_glyph(token: str, data: dict = Body(...), db=Depends(get_db)):
    session = await get_test_session(db, token)
    
    results = session.answers
    candidate = session.candidate
    position = session.position
    
    log_event("generate_glyph", {"results": len(results), "token": token})
    
    # Формируем более детальный промпт
    answers_text = "\n".join([f"Вопрос: {r.get('question', 'Не указан')}\nОтвет: {r.get('answer', 'Нет ответа')}\nТип: {r.get('type', 'unknown')}\n---" for r in results])
    
    user_prompt = f"""Проанализируй результаты интервью кандидата {candidate} на позицию {position}:

{answers_text}

На основе ответов создай:
1. Глиф (символическое представление личности кандидата) - короткий яркий символ или метафору
2. Поведенческий профиль кандидата

Ответ верни СТРОГО в формате JSON:
{{"glyph": "символ или короткая метафора", "profile": "детальный анализ поведенческого профиля"}}"""

    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": AEON_CONTEXT + "\nТы создаёшь точные и креативные глифы для кандидатов на основе их ответов."},
            {"role": "user", "content": user_prompt}
        ],
        "max_tokens": 600,
        "temperature": 0.9
    }
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        
        # Пытаемся найти JSON в ответе
        start_idx = content.find('{')
        end_idx = content.rfind('}') + 1
        
        if start_idx != -1 and end_idx != 0:
            json_content = content[start_idx:end_idx]
            result = pyjson.loads(json_content)
            return result
        else:
            # Если JSON не найден, создаём структурированный ответ
            return {
                "glyph": "🔍 Аналитик",
                "profile": f"Основываясь на ответах, кандидат проявляет аналитические способности. Полный ответ: {content}"
            }
    except Exception as e:
        log_event("glyph_generation_error", {"error": str(e), "token": token})
        return {
            "glyph": "⚡ Потенциал",
            "profile": f"Кандидат показал {len(results)} ответов. Требуется дополнительный анализ для полного профиля."
        }

@router.post("/aeon/summary/{token}")
async def aeon_summary(token: str, db=Depends(get_db)):
    session = await get_test_session(db, token)
    
    candidate = session.candidate
    position = session.position
    history = session.answers
    
    if not history:
        raise HTTPException(status_code=400, detail="Нет данных для анализа")
    
    answers_text = "\n".join([f'Q: {h.get("question", "Не указан")} A: {h.get("answer", "Нет ответа")}' for h in history])
    
    prompt = f"""Проанализируй полное интервью с кандидатом {candidate} на позицию {position}:

{answers_text}

Создай:
1. Глиф (символ личности)
2. Краткую сводку по кандидату 
3. Рекомендацию: брать или нет с обоснованием

Ответ верни в формате JSON: {{"glyph": "...", "summary": "...", "recommendation": "..."}}"""

    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": AEON_CONTEXT},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 700,
        "temperature": 0.7
    }
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        
        result = pyjson.loads(content)
        return result
    except Exception as e:
        log_event("summary_error", {"error": str(e), "token": token})
        score = calculate_score(history, session.questions_asked)
        return {
            "glyph": "📊 Результат",
            "summary": f"Кандидат ответил на {len(history)} вопросов. Оценка: {score}%",
            "recommendation": "Рекомендуется" if score >= 60 else "Требует дополнительной оценки"
        }

@router.post("/aeon/task/{token}")
async def aeon_task(token: str, data: dict = Body(...), db=Depends(get_db)):
    session = await get_test_session(db, token)
    
    candidate = data.get("candidate", session.candidate)
    position = data.get("position", session.position)
    
    prompt = f"""Создай тестовое задание для кандидата {candidate} на позицию {position} на основе проведённого интервью.

История интервью:
{chr(10).join([f'Q: {h.get("question", "")} A: {h.get("answer", "")}' for h in session.answers])}

Создай:
1. Практическое задание релевантное позиции
2. Пример качественного выполнения

Ответ в JSON: {{"task": "подробное описание задания", "example": "пример решения или подход к выполнению"}}"""

    payload = {
        "model": "gpt-3.5-turbo",
        "messages": [
            {"role": "system", "content": AEON_CONTEXT},
            {"role": "user", "content": prompt}
        ],
        "max_tokens": 600,
        "temperature": 0.7
    }
    
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"]
        
        result = pyjson.loads(content)
        return result
    except Exception as e:
        log_event("task_generation_error", {"error": str(e), "token": token})
        return {
            "task": f"Создайте план работы для позиции {position} на первые 30 дней",
            "example": "Пример: 1. Изучение текущих процессов, 2. Знакомство с командой, 3. Анализ задач и постановка целей"
        }

@router.get("/stats")
async def get_stats(db=Depends(get_db)):
    sessions_data = await get_test_session(db, "all") # Получаем все сессии для статистики
    num_sessions = len(sessions_data)
    num_answers = sum(len(s.answers) for s in sessions_data)
    completed_sessions = [s for s in sessions_data if s.completed]
    
    if completed_sessions:
        scores = [calculate_score(s.answers, s.questions_asked) for s in completed_sessions]
        avg_score = sum(scores) / len(scores) if scores else 0
    else:
        avg_score = 0
    
    return {
        "sessions": num_sessions,
        "answers": num_answers,
        "avg_score": round(avg_score, 1),
        "completed": len(completed_sessions)
    }

# Admin endpoints остаются без изменений
@admin_router.get("/admin", response_class=HTMLResponse)
def admin_sessions(request: Request, credentials: HTTPBasicCredentials = Depends(check_admin)):
    session_list = [
        {
            "token": token, 
            "created_at": s["created_at"], 
            "completed": s["completed"], 
            "answers": len(s["answers"]),
            "candidate": s.get("candidate", "Не указан"),
            "position": s.get("position", "Не указана")
        }
        for token, s in sessions.items()
    ]
    return templates.TemplateResponse("admin_sessions.html", {"request": request, "sessions": session_list})

@admin_router.get("/admin/session/{token}", response_class=HTMLResponse)
def admin_session_detail(request: Request, token: str, credentials: HTTPBasicCredentials = Depends(check_admin)):
    session = sessions.get(token)
    if not session:
        return HTMLResponse("<h2>Сессия не найдена</h2>", status_code=404)
    return templates.TemplateResponse("admin_session_detail.html", {"request": request, "token": token, "session": session})

@admin_router.post("/admin/session/{token}/delete")
def admin_delete_session(request: Request, token: str, credentials: HTTPBasicCredentials = Depends(check_admin)):
    sessions.pop(token, None)
    save_sessions(sessions)  # Сохраняем после изменения
    log_event("delete_session", {"token": token})
    return RedirectResponse(url="/admin", status_code=303)

@admin_router.get("/admin/stats", response_class=HTMLResponse)
def admin_stats(request: Request, credentials: HTTPBasicCredentials = Depends(check_admin)):
    total = len(sessions)
    completed = sum(1 for s in sessions.values() if s["completed"])
    active = total - completed
    
    if completed > 0:
        completed_sessions = [s for s in sessions.values() if s["completed"]]
        scores = [calculate_score(s["answers"], s.get("questions_asked", [])) for s in completed_sessions]
        avg_score = sum(scores) / len(scores) if scores else 0
    else:
        avg_score = 0
    
    return templates.TemplateResponse("admin_stats.html", {
        "request": request, 
        "total": total, 
        "completed": completed, 
        "active": active,
        "avg_score": round(avg_score, 1)
    })

@admin_router.get("/admin/log", response_class=HTMLResponse)
def admin_log(request: Request, credentials: HTTPBasicCredentials = Depends(check_admin)):
    return templates.TemplateResponse("admin_log.html", {"request": request, "log": list(reversed(log))})

@admin_router.get("/admin/export/sessions")
def export_sessions(credentials: HTTPBasicCredentials = Depends(check_admin)):
    def generate():
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["token", "created_at", "completed", "answers", "candidate", "position", "score"])
        for token, s in sessions.items():
            score = calculate_score(s["answers"], s.get("questions_asked", [])) if s["completed"] else 0
            writer.writerow([
                token, 
                s["created_at"], 
                s["completed"], 
                len(s["answers"]),
                s.get("candidate", ""),
                s.get("position", ""),
                score
            ])
        yield output.getvalue()
    return StreamingResponse(generate(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=sessions.csv"})

@admin_router.get("/admin/export/log")
def export_log(credentials: HTTPBasicCredentials = Depends(check_admin)):
    def generate():
        output = StringIO()
        writer = csv.writer(output)
        writer.writerow(["time", "action", "details"])
        for entry in log:
            writer.writerow([entry["time"], entry["action"], str(entry["details"])])
        yield output.getvalue()
    return StreamingResponse(generate(), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=log.csv"})

# NFT endpoints
@router.post("/nft/certificate/{token}")
async def create_nft_certificate(token: str, db=Depends(get_db)):
    """Создает NFT сертификат для завершенного теста"""
    session = await get_test_session(db, token)
    
    if not session.completed:
        raise HTTPException(status_code=400, detail="Тест должен быть завершен для создания NFT")
    
    # Получаем данные кандидата и позиции
    candidate_name = session.candidate or "Тестовый кандидат"
    position = session.position or "Тестовая позиция"
    
    if session.candidate_id:
        # Получаем данные реального кандидата
        from app.db_crud import get_candidate
        from app.db_crud import get_position
        candidate = await get_candidate(session.candidate_id)
        if candidate:
            candidate_name = candidate.name
            position_obj = await get_position(candidate.position_id)
            if position_obj:
                position = position_obj.title
    
    score = calculate_score(session.answers, session.questions_asked)
    
    # Получаем дополнительные данные из сессии
    consciousness_type = session.consciousness_type
    archetype = session.archetype
    glyph = session.glyph
    test_date = session.completed_at or session.created_at
    
    # Создаем NFT сертификат
    nft_service = NFTCertificateService()
    result = nft_service.create_nft_certificate(
        candidate_name=candidate_name,
        position=position,
        score=score,
        consciousness_type=consciousness_type,
        archetype=archetype,
        glyph=glyph,
        test_date=test_date
    )
    
    log_event("nft_certificate_created", {
        "token": token,
        "candidate": candidate_name,
        "score": score,
        "success": result.get("success", False)
    })
    
    return result

@router.get("/nft/certificate/{token}")
async def get_nft_certificate(token: str, db=Depends(get_db)):
    """Получает информацию о NFT сертификате"""
    session = await get_test_session(db, token)
    
    if not session.completed:
        raise HTTPException(status_code=400, detail="Тест должен быть завершен")
    
    # Получаем данные кандидата и позиции
    candidate_name = session.candidate or "Тестовый кандидат"
    position = session.position or "Тестовая позиция"
    
    if session.candidate_id:
        # Получаем данные реального кандидата
        from app.db_crud import get_candidate
        from app.db_crud import get_position
        candidate = await get_candidate(session.candidate_id)
        if candidate:
            candidate_name = candidate.name
            position_obj = await get_position(candidate.position_id)
            if position_obj:
                position = position_obj.title
    
    # Возвращаем информацию о сертификате
    return {
        "candidate": candidate_name,
        "position": position,
        "score": calculate_score(session.answers, session.questions_asked),
        "consciousness_type": session.consciousness_type,
        "archetype": session.archetype,
        "glyph": session.glyph,
        "completed_at": session.completed_at,
        "test_duration": session.test_duration
    }

@router.post("/nft/certificate/{token}/download")
async def download_nft_certificate(token: str, db=Depends(get_db)):
    """Скачивает изображение NFT сертификата"""
    session = await get_test_session(db, token)
    
    if not session.completed:
        raise HTTPException(status_code=400, detail="Тест должен быть завершен")
    
    # Получаем данные кандидата и позиции
    candidate_name = session.candidate or "Тестовый кандидат"
    position = session.position or "Тестовая позиция"
    
    if session.candidate_id:
        # Получаем данные реального кандидата
        from app.db_crud import get_candidate
        from app.db_crud import get_position
        candidate = await get_candidate(session.candidate_id)
        if candidate:
            candidate_name = candidate.name
            position_obj = await get_position(candidate.position_id)
            if position_obj:
                position = position_obj.title
    
    score = calculate_score(session.answers, session.questions_asked)
    
    # Получаем дополнительные данные
    consciousness_type = session.consciousness_type
    archetype = session.archetype
    glyph = session.glyph
    test_date = session.completed_at or session.created_at
    
    # Генерируем изображение сертификата
    nft_service = NFTCertificateService()
    image_io = nft_service.generate_certificate_image(
        candidate_name=candidate_name,
        position=position,
        score=score,
        consciousness_type=consciousness_type,
        archetype=archetype,
        glyph=glyph,
        test_date=test_date
    )
    
    # Используем безопасное имя файла
    safe_filename = candidate_name.replace(" ", "_").replace("/", "_").replace("\\", "_")
    safe_filename = "".join(c for c in safe_filename if c.isalnum() or c in "._-")
    
    return StreamingResponse(
        image_io,
        media_type="image/png",
        headers={"Content-Disposition": f"attachment; filename=certificate_{safe_filename}.png"}
    )