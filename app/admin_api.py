from fastapi import APIRouter, HTTPException, status, Depends, Request, Form, Body
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.templating import Jinja2Templates
import secrets
import os
from typing import Optional, List
from datetime import datetime, timezone
import csv
from io import StringIO
import json

from app.crud import (
    create_hr_manager, get_hr_manager, get_all_hr_managers,
    create_position, get_position, get_all_positions,
    create_invitation, get_invitation, get_invitation_by_token, get_invitations_by_hr_manager,
    update_invitation, get_candidate, get_candidates_by_hr_manager, update_candidate,
    create_audit_log, get_audit_logs_by_hr_manager
)
from app.database import get_db
from app.sqlalchemy_models import (
    HRManager, Position, Invitation, Candidate, InvitationStatus, CandidateStatus
)

admin_api_router = APIRouter(prefix="/admin-api", tags=["admin-api"])
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "../templates"))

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
    return credentials

# Дашборд - основной экран админки
@admin_api_router.get("/dashboard", response_class=HTMLResponse)
async def admin_dashboard(
    request: Request, 
    credentials: HTTPBasicCredentials = Depends(check_admin),
    status_filter: Optional[str] = None,
    position_filter: Optional[str] = None,
    consciousness_filter: Optional[str] = None,
    search: Optional[str] = None,
    db = Depends(get_db)
):
    """Основной дашборд админки"""
    candidates_list = await get_candidates_by_hr_manager(db, credentials.username)
    positions_list = await get_all_positions(db)
    
    # Создаем базовую статистику
    stats = {
        "consciousness_distribution": {
            "C1": 0, "C2": 0, "C3": 0, "C4": 0, "C5": 0, "C6": 0,
            "C7": 0, "C8": 0, "C9": 0, "C10": 0, "C11": 0, "C12": 0
        },
        "total_candidates": len(candidates_list),
        "completed_tests": len([c for c in candidates_list if c.consciousness_type]),
        "hired": len([c for c in candidates_list if c.status == "Нанят"]),
        "rejected": len([c for c in candidates_list if c.status == "Не подходит"])
    }
    
    # Подсчитываем распределение типов сознания
    for candidate in candidates_list:
        if candidate.consciousness_type:
            stats["consciousness_distribution"][candidate.consciousness_type] += 1

    # Фильтры (на уровне Python)
    if status_filter:
        candidates_list = [c for c in candidates_list if c.status == status_filter]
    if position_filter:
        candidates_list = [c for c in candidates_list if c.position_id == position_filter]
    if consciousness_filter:
        candidates_list = [c for c in candidates_list if c.consciousness_type == consciousness_filter]
    if search:
        search_lower = search.lower()
        candidates_list = [c for c in candidates_list if search_lower in c.name.lower() or search_lower in c.email.lower()]

    return templates.TemplateResponse("admin_dashboard.html", {
        "request": request,
        "candidates": candidates_list,
        "positions": positions_list,
        "stats": stats,
        "status_filter": status_filter,
        "position_filter": position_filter,
        "consciousness_filter": consciousness_filter,
        "search": search
    })

# Детальный отчет кандидата
@admin_api_router.get("/candidate/{candidate_id}", response_class=HTMLResponse)
async def candidate_detail(
    request: Request, 
    candidate_id: str,
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Детальный отчет кандидата"""
    candidate = await get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Кандидат не найден")
    position = await get_position(db, candidate.position_id)
    invitation = await get_invitation(db, candidate.invitation_id)
    return templates.TemplateResponse("admin_candidate_detail.html", {
        "request": request,
        "candidate": candidate,
        "position": position,
        "invitation": invitation
    })

# API для обновления статуса кандидата
@admin_api_router.post("/candidate/{candidate_id}/status")
async def update_candidate_status_api(
    candidate_id: str,
    status: str,  # теперь просто строка
    notes: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Обновляет статус кандидата"""
    candidate = await get_candidate(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Кандидат не найден")
    await update_candidate(db, candidate_id, status=status, hr_notes=notes or "")
    return {"success": True, "message": "Статус обновлен"}

# Управление приглашениями
@admin_api_router.get("/invitations", response_class=HTMLResponse)
async def invitations_list(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Список приглашений"""
    invitations_list = await get_invitations_by_hr_manager(db, credentials.username)
    positions_list = await get_all_positions(db)
    return templates.TemplateResponse("admin_invitations.html", {
        "request": request,
        "invitations": invitations_list,
        "positions": positions_list
    })

@admin_api_router.post("/invitation/create")
async def create_invitation_api(
    candidate_email: str = Form(...),
    candidate_name: Optional[str] = Form(None),
    position_id: str = Form(...),
    telegram_username: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Создает новое приглашение"""
    try:
        invitation = await create_invitation(
            db=db,
            candidate_email=candidate_email,
            candidate_name=candidate_name or "",
            position_id=position_id,
            hr_manager_id=credentials.username,
            telegram_username=telegram_username or ""
        )
        return {"success": True, "invitation_id": invitation.id, "token": invitation.token}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@admin_api_router.post("/invitation/{invitation_id}/status")
async def update_invitation_status_api(
    invitation_id: str,
    status: str,  # теперь просто строка
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Обновляет статус приглашения"""
    invitation = await get_invitation(db, invitation_id)
    if not invitation:
        raise HTTPException(status_code=404, detail="Приглашение не найдено")
    await update_invitation(db, invitation_id, status=status)
    return {"success": True, "message": "Статус приглашения обновлен"}

# Статистика и аналитика
@admin_api_router.get("/stats", response_class=HTMLResponse)
async def admin_stats_page(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    """Страница статистики"""
    stats = {}  # Можно реализовать get_candidates_stats async
    audit_log = await get_audit_logs_by_hr_manager(db, credentials.username)
    return templates.TemplateResponse("admin_stats.html", {
        "request": request,
        "stats": stats,
        "audit_log": audit_log
    })

@admin_api_router.get("/stats/data")
async def get_stats_data(credentials: HTTPBasicCredentials = Depends(check_admin)):
    stats = {}  # Можно реализовать get_candidates_stats async
    return stats

# Экспорт данных (заглушка)
@admin_api_router.get("/export/candidates")
async def export_candidates(credentials: HTTPBasicCredentials = Depends(check_admin)):
    return JSONResponse({"error": "Экспорт временно не реализован для PostgreSQL"})

@admin_api_router.get("/export/audit")
async def export_audit_log(credentials: HTTPBasicCredentials = Depends(check_admin)):
    return JSONResponse({"error": "Экспорт временно не реализован для PostgreSQL"})

# Управление позициями
@admin_api_router.get("/positions", response_class=HTMLResponse)
async def positions_list(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    positions_list = await get_all_positions(db)
    return templates.TemplateResponse("admin_positions.html", {
        "request": request,
        "positions": positions_list
    })

@admin_api_router.post("/position/create")
async def create_position_api(
    title: str = Form(...),
    department: str = Form(...),
    description: Optional[str] = Form(None),
    requirements: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    try:
        position = await create_position(
            db=db,
            title=title,
            department=department,
            description=description or "",
            requirements=requirements or ""
        )
        return {"success": True, "position_id": position.id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Профиль HR-менеджера
@admin_api_router.get("/profile", response_class=HTMLResponse)
async def hr_profile(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin),
    db = Depends(get_db)
):
    hr_manager = await get_hr_manager_by_email(db, credentials.username)
    if not hr_manager:
        hr_manager = await create_hr_manager(
            db=db,
            name=credentials.username,
            email=f"{credentials.username}@example.com",
            department="HR"
        )
    return templates.TemplateResponse("admin_profile.html", {
        "request": request,
        "hr_manager": hr_manager
    }) 