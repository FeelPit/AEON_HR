import os
import uuid
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Optional, Any
from app.models import (
    HRManager, Position, Invitation, Candidate, TestSession, 
    AuditLog, Department, TestStatus, InvitationStatus, 
    CandidateStatus, ConsciousnessType
)
from app.database import get_db_connection, dict_to_json, json_to_dict

def log_audit(hr_manager_id: str, action: str, target_type: str, target_id: str, details: Optional[Dict] = None):
    """Логирует действие в аудит-лог"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO audit_log (id, hr_manager_id, action, target_type, target_id, details, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        str(uuid.uuid4()),
        hr_manager_id,
        action,
        target_type,
        target_id,
        dict_to_json(details) if details else None,
        datetime.now(timezone.utc)
    ))
    
    conn.commit()
    conn.close()

# Функции для работы с HR-менеджерами
def create_hr_manager(name: str, email: str, department: str) -> HRManager:
    """Создает нового HR-менеджера"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    hr_manager_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc)
    
    cursor.execute("""
        INSERT INTO hr_managers (id, name, email, department, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (hr_manager_id, name, email, department, created_at))
    
    conn.commit()
    conn.close()
    
    log_audit("system", "create_hr_manager", "hr_manager", hr_manager_id, {"name": name, "email": email})
    
    return HRManager(
        id=hr_manager_id,
        name=name,
        email=email,
        department=department,
        created_at=created_at
    )

def get_hr_manager(hr_manager_id: str) -> Optional[HRManager]:
    """Получает HR-менеджера по ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM hr_managers WHERE id = ?", (hr_manager_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return HRManager(
            id=row['id'],
            name=row['name'],
            email=row['email'],
            department=row['department'],
            created_at=datetime.fromisoformat(row['created_at'])
        )
    return None

def get_hr_managers() -> List[HRManager]:
    """Получает всех HR-менеджеров"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM hr_managers ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        HRManager(
            id=row['id'],
            name=row['name'],
            email=row['email'],
            department=row['department'],
            created_at=datetime.fromisoformat(row['created_at'])
        )
        for row in rows
    ]

# Функции для работы с позициями
def create_position(title: str, department: str, description: Optional[str] = None, requirements: Optional[str] = None) -> Position:
    """Создает новую позицию"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    position_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc)
    
    cursor.execute("""
        INSERT INTO positions (id, title, department, description, requirements, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (position_id, title, department, description, requirements, created_at))
    
    conn.commit()
    conn.close()
    
    return Position(
        id=position_id,
        title=title,
        department=department,
        description=description,
        requirements=requirements,
        created_at=created_at
    )

def get_position(position_id: str) -> Optional[Position]:
    """Получает позицию по ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM positions WHERE id = ?", (position_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return Position(
            id=row['id'],
            title=row['title'],
            department=row['department'],
            description=row['description'],
            requirements=row['requirements'],
            created_at=datetime.fromisoformat(row['created_at'])
        )
    return None

def get_positions() -> List[Position]:
    """Получает все позиции"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM positions ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        Position(
            id=row['id'],
            title=row['title'],
            department=row['department'],
            description=row['description'],
            requirements=row['requirements'],
            created_at=datetime.fromisoformat(row['created_at'])
        )
        for row in rows
    ]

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
    conn = get_db_connection()
    cursor = conn.cursor()
    
    invitation_id = str(uuid.uuid4())
    token = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc)
    expires_at = created_at + timedelta(days=expires_in_days)
    
    # Создаем приглашение
    cursor.execute("""
        INSERT INTO invitations (id, candidate_email, candidate_name, position_id, hr_manager_id, 
                                token, status, expires_at, created_at, sent_via, telegram_username)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        invitation_id, candidate_email, candidate_name, position_id, hr_manager_id,
        token, InvitationStatus.SENT, expires_at, created_at, sent_via, telegram_username
    ))
    
    # Создаем кандидата
    candidate_id = str(uuid.uuid4())
    candidate_name = candidate_name or candidate_email.split('@')[0]
    
    cursor.execute("""
        INSERT INTO candidates (id, name, email, position_id, invitation_id, status, invited_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        candidate_id, candidate_name, candidate_email, position_id, invitation_id,
        CandidateStatus.INVITED, created_at
    ))
    
    conn.commit()
    conn.close()
    
    log_audit(hr_manager_id, "create_invitation", "invitation", invitation_id, {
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
            test_url = f"{base_url}/test/{token}"
            
            # Форматируем дату истечения
            expires_date = expires_at.strftime("%d.%m.%Y")
            
            email_sent = await send_invitation_email(
                candidate_email=candidate_email,
                candidate_name=candidate_name,
                position_title=position.title if position else "Специалист",
                test_url=test_url,
                expires_date=expires_date,
                hr_manager_name=hr_manager.name if hr_manager else hr_manager_id,
                company_name=os.getenv("COMPANY_NAME", "Наша компания")
            )
            
            if email_sent:
                log_audit(hr_manager_id, "email_sent", "invitation", invitation_id, {
                    "candidate_email": candidate_email,
                    "email_sent": True
                })
            else:
                log_audit(hr_manager_id, "email_failed", "invitation", invitation_id, {
                    "candidate_email": candidate_email,
                    "email_sent": False
                })
                
        except Exception as e:
            print(f"Ошибка отправки email: {e}")
            log_audit(hr_manager_id, "email_error", "invitation", invitation_id, {
                "error": str(e)
            })
    
    return Invitation(
        id=invitation_id,
        candidate_email=candidate_email,
        candidate_name=candidate_name,
        position_id=position_id,
        hr_manager_id=hr_manager_id,
        token=token,
        status=InvitationStatus.SENT,
        expires_at=expires_at,
        created_at=created_at,
        sent_via=sent_via,
        telegram_username=telegram_username
    )

def get_invitation(invitation_id: str) -> Optional[Invitation]:
    """Получает приглашение по ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM invitations WHERE id = ?", (invitation_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return Invitation(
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
        )
    return None

def get_invitation_by_token(token: str) -> Optional[Invitation]:
    """Получает приглашение по токену"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM invitations WHERE token = ?", (token,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return Invitation(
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
        )
    return None

def get_invitations_by_hr_manager(hr_manager_id: str) -> List[Invitation]:
    """Получает приглашения HR-менеджера"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM invitations WHERE hr_manager_id = ? ORDER BY created_at DESC", (hr_manager_id,))
    rows = cursor.fetchall()
    conn.close()
    
    return [
        Invitation(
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
        )
        for row in rows
    ]

def update_invitation_status(invitation_id: str, status: InvitationStatus, hr_manager_id: str):
    """Обновляет статус приглашения"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("UPDATE invitations SET status = ? WHERE id = ?", (status, invitation_id))
    conn.commit()
    conn.close()
    
    log_audit(hr_manager_id, "update_invitation_status", "invitation", invitation_id, {"status": status})

# Функции для работы с кандидатами
def get_candidate(candidate_id: str) -> Optional[Candidate]:
    """Получает кандидата по ID"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM candidates WHERE id = ?", (candidate_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return Candidate(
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
        )
    return None

def get_candidates_by_hr_manager(hr_manager_id: str) -> List[Candidate]:
    """Получает кандидатов HR-менеджера"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT c.* FROM candidates c
        JOIN invitations i ON c.invitation_id = i.id
        WHERE i.hr_manager_id = ?
        ORDER BY c.invited_at DESC
    """, (hr_manager_id,))
    rows = cursor.fetchall()
    conn.close()
    
    return [
        Candidate(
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
        )
        for row in rows
    ]

def update_candidate_status(candidate_id: str, status: CandidateStatus, hr_manager_id: str, notes: Optional[str] = None):
    """Обновляет статус кандидата"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if notes:
        cursor.execute("UPDATE candidates SET status = ?, hr_notes = ? WHERE id = ?", (status, notes, candidate_id))
    else:
        cursor.execute("UPDATE candidates SET status = ? WHERE id = ?", (status, candidate_id))
    
    conn.commit()
    conn.close()
    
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
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE candidates 
        SET consciousness_type = ?, archetype = ?, score = ?, glyph = ?, 
            test_duration = ?, test_completed_at = ?, soft_skills = ?, behavioral_profile = ?
        WHERE id = ?
    """, (
        consciousness_type, archetype, score, glyph, test_duration,
        datetime.now(timezone.utc), dict_to_json(soft_skills) if soft_skills else None,
        dict_to_json(behavioral_profile) if behavioral_profile else None, candidate_id
    ))
    
    conn.commit()
    conn.close()

# Функции для статистики
def get_candidates_stats(hr_manager_id: Optional[str] = None) -> Dict[str, Any]:
    """Получает статистику по кандидатам"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if hr_manager_id:
        cursor.execute("""
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN score IS NOT NULL THEN 1 ELSE 0 END) as completed,
                   AVG(score) as avg_score
            FROM candidates c
            JOIN invitations i ON c.invitation_id = i.id
            WHERE i.hr_manager_id = ?
        """, (hr_manager_id,))
    else:
        cursor.execute("""
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN score IS NOT NULL THEN 1 ELSE 0 END) as completed,
                   AVG(score) as avg_score
            FROM candidates
        """)
    
    row = cursor.fetchone()
    conn.close()
    
    return {
        "total_candidates": row['total'],
        "completed_tests": row['completed'],
        "avg_score": round(row['avg_score'], 2) if row['avg_score'] else 0
    }

def get_audit_log(hr_manager_id: Optional[str] = None, limit: int = 100) -> List[AuditLog]:
    """Получает аудит-лог"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    if hr_manager_id:
        cursor.execute("""
            SELECT * FROM audit_log 
            WHERE hr_manager_id = ? 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (hr_manager_id, limit))
    else:
        cursor.execute("""
            SELECT * FROM audit_log 
            ORDER BY timestamp DESC 
            LIMIT ?
        """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [
        AuditLog(
            id=row['id'],
            hr_manager_id=row['hr_manager_id'],
            action=row['action'],
            target_type=row['target_type'],
            target_id=row['target_id'],
            details=json_to_dict(row['details']) if row['details'] else None,
            timestamp=datetime.fromisoformat(row['timestamp'])
        )
        for row in rows
    ]

# Инициализация тестовых данных
def init_test_data():
    """Инициализирует тестовые данные"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Проверяем, есть ли уже данные
    cursor.execute("SELECT COUNT(*) as count FROM hr_managers")
    hr_count = cursor.fetchone()['count']
    
    cursor.execute("SELECT COUNT(*) as count FROM positions")
    pos_count = cursor.fetchone()['count']
    
    if hr_count == 0:
        create_hr_manager("Анна Петрова", "anna@company.com", "HR")
        create_hr_manager("Михаил Сидоров", "mikhail@company.com", "IT")
    
    if pos_count == 0:
        create_position("Frontend Developer", "IT", "Разработка пользовательского интерфейса")
        create_position("Backend Developer", "IT", "Разработка серверной части")
        create_position("HR Manager", "HR", "Управление персоналом")
        create_position("Product Manager", "Product", "Управление продуктом")
    
    conn.close()

# Функции для экспорта
def export_candidates_csv(hr_manager_id: Optional[str] = None) -> str:
    """Экспортирует кандидатов в CSV"""
    import csv
    from io import StringIO
    
    candidates_list = get_candidates_by_hr_manager(hr_manager_id) if hr_manager_id else []
    if not hr_manager_id:
        # Получаем всех кандидатов
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM candidates ORDER BY invited_at DESC")
        rows = cursor.fetchall()
        conn.close()
        
        candidates_list = [
            Candidate(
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
            )
            for row in rows
        ]
    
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

# Функции для работы с сессиями тестирования
def link_session_to_candidate(token: str, candidate_id: str):
    """Связывает сессию тестирования с кандидатом"""
    from app.api import sessions
    if token in sessions:
        sessions[token]["candidate_id"] = candidate_id
        from app.api import save_sessions
        save_sessions(sessions)

# Инициализируем тестовые данные при импорте
init_test_data() 