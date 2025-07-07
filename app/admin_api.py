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

from app.admin_data_db import (
    create_hr_manager, get_hr_manager, get_hr_managers,
    create_position, get_position, get_positions,
    create_invitation, get_invitation, get_invitations_by_hr_manager,
    get_candidate, get_candidates_by_hr_manager, update_candidate_status,
    get_candidates_stats, get_audit_log, export_candidates_csv,
    update_invitation_status, get_invitation_by_token,
    link_session_to_candidate, update_candidate_test_results
)
from app.database import get_db_connection, json_to_dict
from app.models import (
    InvitationStatus, CandidateStatus, ConsciousnessType,
    HRManager, Position, Invitation, Candidate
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
def admin_dashboard(
    request: Request, 
    credentials: HTTPBasicCredentials = Depends(check_admin),
    status_filter: Optional[str] = None,
    position_filter: Optional[str] = None,
    consciousness_filter: Optional[str] = None,
    search: Optional[str] = None
):
    """Основной дашборд админки"""
    # Получаем всех кандидатов (в реальной системе здесь была бы фильтрация по HR-менеджеру)
    candidates_list = []
    
    # Получаем всех кандидатов из базы данных
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM candidates ORDER BY invited_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    for row in rows:
        candidates_list.append(Candidate(
            id=row['id'],
            name=row['name'],
            email=row['email'],
            position_id=row['position_id'],
            invitation_id=row['invitation_id'],
            status=row['status'],
            invited_at=datetime.fromisoformat(row['invited_at']),
            consciousness_type=row['consciousness_type'],
            archetype=row['archetype'],
            score=row['score'],
            glyph=row['glyph'],
            test_duration=row['test_duration'],
            test_completed_at=datetime.fromisoformat(row['test_completed_at']) if row['test_completed_at'] else None,
            soft_skills=json_to_dict(row['soft_skills']) if row['soft_skills'] else None,
            behavioral_profile=json_to_dict(row['behavioral_profile']) if row['behavioral_profile'] else None,
            hr_notes=row['hr_notes']
        ))
    
    # Применяем фильтры
    if status_filter:
        candidates_list = [c for c in candidates_list if c.status == status_filter]
    
    if position_filter:
        candidates_list = [c for c in candidates_list if c.position_id == position_filter]
    
    if consciousness_filter:
        candidates_list = [c for c in candidates_list if c.consciousness_type == consciousness_filter]
    
    if search:
        search_lower = search.lower()
        candidates_list = [c for c in candidates_list 
                          if search_lower in c.name.lower() 
                          or search_lower in c.email.lower()]
    
    # Получаем позиции для фильтров
    positions_list = get_positions()
    
    # Статистика
    stats = get_candidates_stats()
    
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
def candidate_detail(
    request: Request, 
    candidate_id: str,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Детальный отчет кандидата"""
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Кандидат не найден")
    
    position = get_position(candidate.position_id)
    invitation = get_invitation(candidate.invitation_id)
    
    return templates.TemplateResponse("admin_candidate_detail.html", {
        "request": request,
        "candidate": candidate,
        "position": position,
        "invitation": invitation
    })

# API для обновления статуса кандидата
@admin_api_router.post("/candidate/{candidate_id}/status")
def update_candidate_status_api(
    candidate_id: str,
    status: CandidateStatus,
    notes: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Обновляет статус кандидата"""
    candidate = get_candidate(candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Кандидат не найден")
    
    update_candidate_status(candidate_id, status, credentials.username, notes)
    
    return {"success": True, "message": "Статус обновлен"}

# Управление приглашениями
@admin_api_router.get("/invitations", response_class=HTMLResponse)
def invitations_list(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Список приглашений"""
    invitations_list = []
    
    # Получаем все приглашения из базы данных
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM invitations ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    for row in rows:
        invitations_list.append(Invitation(
            id=row['id'],
            candidate_email=row['candidate_email'],
            candidate_name=row['candidate_name'],
            position_id=row['position_id'],
            hr_manager_id=row['hr_manager_id'],
            token=row['token'],
            status=row['status'],
            expires_at=datetime.fromisoformat(row['expires_at']),
            created_at=datetime.fromisoformat(row['created_at']),
            sent_via=row['sent_via'],
            telegram_username=row['telegram_username']
        ))
    
    positions_list = get_positions()
    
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
    expires_in_days: int = Form(7),
    sent_via: str = Form("email"),
    telegram_username: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Создает новое приглашение"""
    try:
        invitation = await create_invitation(
            candidate_email=candidate_email,
            candidate_name=candidate_name,
            position_id=position_id,
            hr_manager_id=credentials.username,
            expires_in_days=expires_in_days,
            sent_via=sent_via,
            telegram_username=telegram_username
        )
        return {"success": True, "invitation_id": invitation.id, "token": invitation.token}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@admin_api_router.post("/invitation/{invitation_id}/status")
def update_invitation_status_api(
    invitation_id: str,
    status: InvitationStatus,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Обновляет статус приглашения"""
    invitation = get_invitation(invitation_id)
    if not invitation:
        raise HTTPException(status_code=404, detail="Приглашение не найдено")
    
    update_invitation_status(invitation_id, status, credentials.username)
    return {"success": True, "message": "Статус приглашения обновлен"}

# Статистика и аналитика
@admin_api_router.get("/stats", response_class=HTMLResponse)
def admin_stats_page(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Страница статистики"""
    stats = get_candidates_stats()
    audit_log = get_audit_log(limit=50)
    
    return templates.TemplateResponse("admin_stats.html", {
        "request": request,
        "stats": stats,
        "audit_log": audit_log
    })

@admin_api_router.get("/stats/data")
def get_stats_data(credentials: HTTPBasicCredentials = Depends(check_admin)):
    """API для получения данных статистики"""
    stats = get_candidates_stats()
    return stats

# Экспорт данных
@admin_api_router.get("/export/candidates")
def export_candidates(
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Экспортирует кандидатов в CSV"""
    csv_data = export_candidates_csv()
    
    def generate():
        yield csv_data
    
    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=candidates_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
    )

@admin_api_router.get("/export/audit")
def export_audit_log(
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Экспортирует аудит-лог в CSV"""
    audit_log = get_audit_log()
    
    output = StringIO()
    writer = csv.writer(output)
    
    writer.writerow(["Время", "HR-менеджер", "Действие", "Тип объекта", "ID объекта", "Детали"])
    
    for entry in audit_log:
        writer.writerow([
            entry.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            entry.hr_manager_id,
            entry.action,
            entry.target_type,
            entry.target_id,
            json.dumps(entry.details) if entry.details else ""
        ])
    
    def generate():
        yield output.getvalue()
    
    return StreamingResponse(
        generate(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=audit_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
    )

# Управление позициями
@admin_api_router.get("/positions", response_class=HTMLResponse)
def positions_list(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Список позиций"""
    positions_list = get_positions()
    
    return templates.TemplateResponse("admin_positions.html", {
        "request": request,
        "positions": positions_list
    })

@admin_api_router.post("/position/create")
def create_position_api(
    title: str = Form(...),
    department: str = Form(...),
    description: Optional[str] = Form(None),
    requirements: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Создает новую позицию"""
    try:
        position = create_position(
            title=title,
            department=department,
            description=description,
            requirements=requirements
        )
        return {"success": True, "position_id": position.id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# API для интеграции с тестированием
@admin_api_router.post("/link-session")
def link_session_to_candidate_api(
    token: str = Form(...),
    candidate_id: str = Form(...),
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Связывает сессию тестирования с кандидатом"""
    try:
        link_session_to_candidate(token, candidate_id)
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@admin_api_router.post("/update-test-results")
def update_test_results_api(
    candidate_id: str = Form(...),
    consciousness_type: ConsciousnessType = Form(...),
    archetype: str = Form(...),
    score: int = Form(...),
    glyph: str = Form(...),
    test_duration: int = Form(...),
    soft_skills: Optional[str] = Form(None),
    behavioral_profile: Optional[str] = Form(None),
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Обновляет результаты теста кандидата"""
    try:
        soft_skills_dict = json.loads(soft_skills) if soft_skills else None
        behavioral_profile_dict = json.loads(behavioral_profile) if behavioral_profile else None
        
        update_candidate_test_results(
            candidate_id=candidate_id,
            consciousness_type=consciousness_type,
            archetype=archetype,
            score=score,
            glyph=glyph,
            test_duration=test_duration,
            soft_skills=soft_skills_dict,
            behavioral_profile=behavioral_profile_dict
        )
        return {"success": True}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

# Профиль HR-менеджера
@admin_api_router.get("/profile", response_class=HTMLResponse)
def hr_profile(
    request: Request,
    credentials: HTTPBasicCredentials = Depends(check_admin)
):
    """Профиль HR-менеджера"""
    hr_manager = get_hr_manager(credentials.username)
    if not hr_manager:
        # Создаем профиль если не существует
        hr_manager = create_hr_manager(
            name=credentials.username,
            email=f"{credentials.username}@company.com",
            department="HR"
        )
    
    # Статистика HR-менеджера
    hr_stats = get_candidates_stats(credentials.username)
    hr_invitations = get_invitations_by_hr_manager(credentials.username)
    
    return templates.TemplateResponse("admin_profile.html", {
        "request": request,
        "hr_manager": hr_manager,
        "stats": hr_stats,
        "invitations_count": len(hr_invitations)
    }) 