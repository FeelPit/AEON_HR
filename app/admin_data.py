import os
import pickle
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from app.models import (
    HRManager, Position, Invitation, Candidate, TestSession, 
    AuditLog, Department, TestStatus, InvitationStatus, 
    CandidateStatus, ConsciousnessType
)

# Файлы для хранения данных
DATA_DIR = os.getenv("DATA_DIR", "/app/data")
os.makedirs(DATA_DIR, exist_ok=True)

HR_MANAGERS_FILE = os.path.join(DATA_DIR, "hr_managers.pkl")
POSITIONS_FILE = os.path.join(DATA_DIR, "positions.pkl")
INVITATIONS_FILE = os.path.join(DATA_DIR, "invitations.pkl")
CANDIDATES_FILE = os.path.join(DATA_DIR, "candidates.pkl")
DEPARTMENTS_FILE = os.path.join(DATA_DIR, "departments.pkl")
AUDIT_LOG_FILE = os.path.join(DATA_DIR, "audit_log.pkl")

def load_data(file_path: str, default: Any = None):
    """Загружает данные из файла"""
    try:
        if os.path.exists(file_path):
            with open(file_path, 'rb') as f:
                return pickle.load(f)
    except Exception as e:
        print(f"Ошибка загрузки данных из {file_path}: {e}")
    return default if default is not None else {}

def save_data(data: Any, file_path: str):
    """Сохраняет данные в файл"""
    try:
        with open(file_path, 'wb') as f:
            pickle.dump(data, f)
    except Exception as e:
        print(f"Ошибка сохранения данных в {file_path}: {e}")

# Загружаем данные при старте
hr_managers = load_data(HR_MANAGERS_FILE, {})
positions = load_data(POSITIONS_FILE, {})
invitations = load_data(INVITATIONS_FILE, {})
candidates = load_data(CANDIDATES_FILE, {})
departments = load_data(DEPARTMENTS_FILE, {})
audit_log = load_data(AUDIT_LOG_FILE, [])

def log_audit(hr_manager_id: str, action: str, target_type: str, target_id: str, details: Optional[Dict] = None):
    """Логирует действие в аудит-лог"""
    audit_entry = AuditLog(
        id=str(uuid.uuid4()),
        hr_manager_id=hr_manager_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
        timestamp=datetime.now(timezone.utc)
    )
    audit_log.append(audit_entry)
    save_data(audit_log, AUDIT_LOG_FILE)

# Функции для работы с HR-менеджерами
def create_hr_manager(name: str, email: str, department: str) -> HRManager:
    """Создает нового HR-менеджера"""
    hr_manager = HRManager(
        id=str(uuid.uuid4()),
        name=name,
        email=email,
        department=department,
        created_at=datetime.now(timezone.utc)
    )
    hr_managers[hr_manager.id] = hr_manager
    save_data(hr_managers, HR_MANAGERS_FILE)
    log_audit("system", "create_hr_manager", "hr_manager", hr_manager.id, {"name": name, "email": email})
    return hr_manager

def get_hr_manager(hr_manager_id: str) -> Optional[HRManager]:
    """Получает HR-менеджера по ID"""
    return hr_managers.get(hr_manager_id)

def get_hr_managers() -> List[HRManager]:
    """Получает всех HR-менеджеров"""
    return list(hr_managers.values())

# Функции для работы с позициями
def create_position(title: str, department: str, description: Optional[str] = None, requirements: Optional[str] = None) -> Position:
    """Создает новую позицию"""
    position = Position(
        id=str(uuid.uuid4()),
        title=title,
        department=department,
        description=description,
        requirements=requirements,
        created_at=datetime.now(timezone.utc)
    )
    positions[position.id] = position
    save_data(positions, POSITIONS_FILE)
    return position

def get_position(position_id: str) -> Optional[Position]:
    """Получает позицию по ID"""
    return positions.get(position_id)

def get_positions() -> List[Position]:
    """Получает все позиции"""
    return list(positions.values())

# Функции для работы с приглашениями
async def create_invitation(
    candidate_email: str, 
    position_id: str, 
    hr_manager_id: str, 
    candidate_name: Optional[str] = None,
    expires_in_days: int = 7,
    sent_via: str = "email",
    telegram_username: Optional[str] = None
) -> Invitation:
    """Создает новое приглашение"""
    invitation = Invitation(
        id=str(uuid.uuid4()),
        candidate_email=candidate_email,
        candidate_name=candidate_name,
        position_id=position_id,
        hr_manager_id=hr_manager_id,
        token=str(uuid.uuid4()),
        status=InvitationStatus.SENT,
        expires_at=datetime.now(timezone.utc) + timedelta(days=expires_in_days),
        created_at=datetime.now(timezone.utc),
        sent_via=sent_via,
        telegram_username=telegram_username
    )
    invitations[invitation.id] = invitation
    save_data(invitations, INVITATIONS_FILE)
    
    # Создаем кандидата
    candidate = Candidate(
        id=str(uuid.uuid4()),
        name=candidate_name or candidate_email.split('@')[0],
        email=candidate_email,
        position_id=position_id,
        invitation_id=invitation.id,
        status=CandidateStatus.INVITED,
        invited_at=datetime.now(timezone.utc)
    )
    candidates[candidate.id] = candidate
    save_data(candidates, CANDIDATES_FILE)
    
    log_audit(hr_manager_id, "create_invitation", "invitation", invitation.id, {
        "candidate_email": candidate_email,
        "position_id": position_id
    })
    
    # Отправляем email приглашение
    if sent_via == "email":
        try:
            from app.email_service import send_invitation_email
            position = get_position(position_id)
            hr_manager = get_hr_manager(hr_manager_id)
            
            # Формируем URL для тестирования
            base_url = os.getenv("BASE_URL", "https://aeon-hr-interview-c0238c9f48f7.herokuapp.com")
            test_url = f"{base_url}/test/{invitation.token}"
            
            # Форматируем дату истечения
            expires_date = invitation.expires_at.strftime("%d.%m.%Y")
            
            email_sent = await send_invitation_email(
                candidate_email=candidate_email,
                candidate_name=candidate.name,
                position_title=position.title if position else "Специалист",
                test_url=test_url,
                expires_date=expires_date,
                hr_manager_name=hr_manager.name if hr_manager else hr_manager_id,
                company_name=os.getenv("COMPANY_NAME", "Наша компания")
            )
            
            if email_sent:
                log_audit(hr_manager_id, "email_sent", "invitation", invitation.id, {
                    "candidate_email": candidate_email,
                    "email_sent": True
                })
            else:
                log_audit(hr_manager_id, "email_failed", "invitation", invitation.id, {
                    "candidate_email": candidate_email,
                    "email_sent": False
                })
                
        except Exception as e:
            print(f"Ошибка отправки email: {e}")
            log_audit(hr_manager_id, "email_error", "invitation", invitation.id, {
                "error": str(e)
            })
    
    return invitation

def get_invitation(invitation_id: str) -> Optional[Invitation]:
    """Получает приглашение по ID"""
    return invitations.get(invitation_id)

def get_invitation_by_token(token: str) -> Optional[Invitation]:
    """Получает приглашение по токену"""
    for invitation in invitations.values():
        if invitation.token == token:
            return invitation
    return None

def get_invitations_by_hr_manager(hr_manager_id: str) -> List[Invitation]:
    """Получает приглашения HR-менеджера"""
    return [inv for inv in invitations.values() if inv.hr_manager_id == hr_manager_id]

def update_invitation_status(invitation_id: str, status: InvitationStatus, hr_manager_id: str):
    """Обновляет статус приглашения"""
    if invitation_id in invitations:
        invitations[invitation_id].status = status
        save_data(invitations, INVITATIONS_FILE)
        log_audit(hr_manager_id, "update_invitation_status", "invitation", invitation_id, {"status": status})

# Функции для работы с кандидатами
def get_candidate(candidate_id: str) -> Optional[Candidate]:
    """Получает кандидата по ID"""
    return candidates.get(candidate_id)

def get_candidates_by_hr_manager(hr_manager_id: str) -> List[Candidate]:
    """Получает кандидатов HR-менеджера"""
    hr_invitations = get_invitations_by_hr_manager(hr_manager_id)
    hr_invitation_ids = [inv.id for inv in hr_invitations]
    return [cand for cand in candidates.values() if cand.invitation_id in hr_invitation_ids]

def update_candidate_status(candidate_id: str, status: CandidateStatus, hr_manager_id: str, notes: Optional[str] = None):
    """Обновляет статус кандидата"""
    if candidate_id in candidates:
        candidates[candidate_id].status = status
        if notes:
            candidates[candidate_id].hr_notes = notes
        save_data(candidates, CANDIDATES_FILE)
        log_audit(hr_manager_id, "update_candidate_status", "candidate", candidate_id, {
            "status": status,
            "notes": notes
        })

def update_candidate_test_results(
    candidate_id: str, 
    consciousness_type: ConsciousnessType,
    archetype: str,
    score: int,
    glyph: str,
    test_duration: int,
    soft_skills: Optional[Dict] = None,
    behavioral_profile: Optional[Dict] = None
):
    """Обновляет результаты теста кандидата"""
    if candidate_id in candidates:
        candidates[candidate_id].consciousness_type = consciousness_type
        candidates[candidate_id].archetype = archetype
        candidates[candidate_id].score = score
        candidates[candidate_id].glyph = glyph
        candidates[candidate_id].test_duration = test_duration
        candidates[candidate_id].test_completed_at = datetime.now(timezone.utc)
        candidates[candidate_id].soft_skills = soft_skills
        candidates[candidate_id].behavioral_profile = behavioral_profile
        save_data(candidates, CANDIDATES_FILE)

# Функции для работы с сессиями тестирования
def link_session_to_candidate(token: str, candidate_id: str):
    """Связывает сессию тестирования с кандидатом"""
    from app.api import sessions
    if token in sessions:
        sessions[token]["candidate_id"] = candidate_id
        from app.api import save_sessions
        save_sessions(sessions)

def get_candidate_by_session_token(token: str) -> Optional[Candidate]:
    """Получает кандидата по токену сессии"""
    from app.api import sessions
    if token in sessions:
        candidate_id = sessions[token].get("candidate_id")
        if candidate_id:
            return get_candidate(candidate_id)
    return None

# Функции для статистики
def get_candidates_stats(hr_manager_id: Optional[str] = None) -> Dict[str, Any]:
    """Получает статистику по кандидатам"""
    candidates_list = candidates.values()
    if hr_manager_id:
        candidates_list = get_candidates_by_hr_manager(hr_manager_id)
    
    total_candidates = len(candidates_list)
    completed_tests = len([c for c in candidates_list if c.score is not None])
    avg_score = 0
    consciousness_distribution = {}
    
    if completed_tests > 0:
        scores = [c.score for c in candidates_list if c.score is not None]
        avg_score = sum(scores) / len(scores)
        
        for candidate in candidates_list:
            if candidate.consciousness_type:
                consciousness_distribution[candidate.consciousness_type] = \
                    consciousness_distribution.get(candidate.consciousness_type, 0) + 1
    
    return {
        "total_candidates": total_candidates,
        "completed_tests": completed_tests,
        "avg_score": round(avg_score, 2),
        "consciousness_distribution": consciousness_distribution
    }

def get_audit_log(hr_manager_id: Optional[str] = None, limit: int = 100) -> List[AuditLog]:
    """Получает аудит-лог"""
    log = audit_log.copy()
    if hr_manager_id:
        log = [entry for entry in log if entry.hr_manager_id == hr_manager_id]
    return sorted(log, key=lambda x: x.timestamp, reverse=True)[:limit]

# Функции для экспорта
def export_candidates_csv(hr_manager_id: Optional[str] = None) -> str:
    """Экспортирует кандидатов в CSV"""
    import csv
    from io import StringIO
    
    candidates_list = candidates.values()
    if hr_manager_id:
        candidates_list = get_candidates_by_hr_manager(hr_manager_id)
    
    output = StringIO()
    writer = csv.writer(output)
    
    # Заголовки
    writer.writerow([
        "ID", "Имя", "Email", "Позиция", "Статус", "Тип сознания", 
        "Архетип", "Баллы", "Длительность теста", "Дата приглашения", 
        "Дата завершения теста", "Заметки HR"
    ])
    
    for candidate in candidates_list:
        position = get_position(candidate.position_id)
        position_title = position.title if position else "Неизвестно"
        
        writer.writerow([
            candidate.id,
            candidate.name,
            candidate.email,
            position_title,
            candidate.status,
            candidate.consciousness_type or "",
            candidate.archetype or "",
            candidate.score or "",
            candidate.test_duration or "",
            candidate.invited_at.strftime("%Y-%m-%d %H:%M:%S"),
            candidate.test_completed_at.strftime("%Y-%m-%d %H:%M:%S") if candidate.test_completed_at else "",
            candidate.hr_notes or ""
        ])
    
    return output.getvalue()

# Инициализация тестовых данных
def init_test_data():
    """Инициализирует тестовые данные"""
    if not hr_managers:
        create_hr_manager("Анна Петрова", "anna@company.com", "HR")
        create_hr_manager("Михаил Сидоров", "mikhail@company.com", "IT")
    
    if not positions:
        create_position("Frontend Developer", "IT", "Разработка пользовательского интерфейса")
        create_position("Backend Developer", "IT", "Разработка серверной части")
        create_position("HR Manager", "HR", "Управление персоналом")
        create_position("Product Manager", "Product", "Управление продуктом")

# Инициализируем тестовые данные при импорте
init_test_data() 