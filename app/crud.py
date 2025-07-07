import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, delete
from sqlalchemy.orm import selectinload
from app.sqlalchemy_models import (
    HRManager, Position, Invitation, Candidate, 
    TestSession, AuditLog, InvitationStatus, CandidateStatus
)

# CRUD операции для HR менеджеров
async def create_hr_manager(db: AsyncSession, name: str, email: str, department: str) -> HRManager:
    hr_manager = HRManager(
        id=str(uuid.uuid4()),
        name=name,
        email=email,
        department=department
    )
    db.add(hr_manager)
    await db.commit()
    await db.refresh(hr_manager)
    return hr_manager

async def get_hr_manager(db: AsyncSession, hr_manager_id: str) -> Optional[HRManager]:
    result = await db.execute(
        select(HRManager).where(HRManager.id == hr_manager_id)
    )
    return result.scalar_one_or_none()

async def get_hr_manager_by_email(db: AsyncSession, email: str) -> Optional[HRManager]:
    result = await db.execute(
        select(HRManager).where(HRManager.email == email)
    )
    return result.scalar_one_or_none()

async def get_all_hr_managers(db: AsyncSession) -> List[HRManager]:
    result = await db.execute(select(HRManager))
    return result.scalars().all()

async def update_hr_manager(db: AsyncSession, hr_manager_id: str, **kwargs) -> Optional[HRManager]:
    await db.execute(
        update(HRManager).where(HRManager.id == hr_manager_id).values(**kwargs)
    )
    await db.commit()
    return await get_hr_manager(db, hr_manager_id)

# CRUD операции для позиций
async def create_position(db: AsyncSession, title: str, department: str, description: str = None, requirements: str = None) -> Position:
    position = Position(
        id=str(uuid.uuid4()),
        title=title,
        department=department,
        description=description,
        requirements=requirements
    )
    db.add(position)
    await db.commit()
    await db.refresh(position)
    return position

async def get_position(db: AsyncSession, position_id: str) -> Optional[Position]:
    result = await db.execute(
        select(Position).where(Position.id == position_id)
    )
    return result.scalar_one_or_none()

async def get_all_positions(db: AsyncSession) -> List[Position]:
    result = await db.execute(select(Position))
    return result.scalars().all()

async def update_position(db: AsyncSession, position_id: str, **kwargs) -> Optional[Position]:
    await db.execute(
        update(Position).where(Position.id == position_id).values(**kwargs)
    )
    await db.commit()
    return await get_position(db, position_id)

async def delete_position(db: AsyncSession, position_id: str) -> bool:
    result = await db.execute(
        delete(Position).where(Position.id == position_id)
    )
    await db.commit()
    return result.rowcount > 0

# CRUD операции для приглашений
async def create_invitation(
    db: AsyncSession, 
    candidate_email: str, 
    position_id: str, 
    hr_manager_id: str,
    candidate_name: str = None,
    telegram_username: str = None
) -> Invitation:
    token = str(uuid.uuid4())
    expires_at = datetime.now() + timedelta(days=7)
    
    invitation = Invitation(
        id=str(uuid.uuid4()),
        candidate_email=candidate_email,
        candidate_name=candidate_name,
        position_id=position_id,
        hr_manager_id=hr_manager_id,
        token=token,
        expires_at=expires_at,
        sent_via="email",
        telegram_username=telegram_username
    )
    db.add(invitation)
    await db.commit()
    await db.refresh(invitation)
    
    # Отправляем email приглашение
    try:
        import os
        from app.email_service import send_invitation_email
        
        # Получаем данные позиции и HR-менеджера
        position = await get_position(db, position_id)
        hr_manager = await get_hr_manager(db, hr_manager_id)
        
        # Формируем URL для тестирования
        base_url = os.getenv("BASE_URL", "https://aeon-hr-interview-c0238c9f48f7.herokuapp.com")
        test_url = f"{base_url}/test/{token}"
        
        # Форматируем дату истечения
        expires_date = expires_at.strftime("%d.%m.%Y")
        
        email_sent = await send_invitation_email(
            candidate_email=candidate_email,
            candidate_name=candidate_name or "",
            position_title=position.title if position else "Специалист",
            test_url=test_url,
            expires_date=expires_date,
            hr_manager_name=hr_manager.name if hr_manager else hr_manager_id,
            company_name=os.getenv("COMPANY_NAME", "Наша компания")
        )
        
        if email_sent:
            # Логируем успешную отправку
            await create_audit_log(
                db, hr_manager_id, "email_sent", "invitation", invitation.id,
                {"candidate_email": candidate_email, "email_sent": True}
            )
        else:
            # Логируем неудачную отправку
            await create_audit_log(
                db, hr_manager_id, "email_failed", "invitation", invitation.id,
                {"candidate_email": candidate_email, "email_sent": False}
            )
            
    except Exception as e:
        import logging
        logging.error(f"Ошибка отправки email для приглашения {invitation.id}: {e}")
        # Логируем ошибку
        await create_audit_log(
            db, hr_manager_id, "email_error", "invitation", invitation.id,
            {"error": str(e)}
        )
    
    return invitation

async def get_invitation(db: AsyncSession, invitation_id: str) -> Optional[Invitation]:
    result = await db.execute(
        select(Invitation)
        .options(selectinload(Invitation.position), selectinload(Invitation.hr_manager))
        .where(Invitation.id == invitation_id)
    )
    return result.scalar_one_or_none()

async def get_invitation_by_token(db: AsyncSession, token: str) -> Optional[Invitation]:
    result = await db.execute(
        select(Invitation)
        .options(selectinload(Invitation.position), selectinload(Invitation.hr_manager))
        .where(Invitation.token == token)
    )
    return result.scalar_one_or_none()

async def get_invitations_by_hr_manager(db: AsyncSession, hr_manager_id: str) -> List[Invitation]:
    result = await db.execute(
        select(Invitation)
        .options(selectinload(Invitation.position))
        .where(Invitation.hr_manager_id == hr_manager_id)
        .order_by(Invitation.created_at.desc())
    )
    return result.scalars().all()

async def update_invitation(db: AsyncSession, invitation_id: str, **kwargs) -> Optional[Invitation]:
    await db.execute(
        update(Invitation).where(Invitation.id == invitation_id).values(**kwargs)
    )
    await db.commit()
    return await get_invitation(db, invitation_id)

# CRUD операции для кандидатов
async def create_candidate(
    db: AsyncSession,
    name: str,
    email: str,
    position_id: str,
    invitation_id: str
) -> Candidate:
    candidate = Candidate(
        id=str(uuid.uuid4()),
        name=name,
        email=email,
        position_id=position_id,
        invitation_id=invitation_id
    )
    db.add(candidate)
    await db.commit()
    await db.refresh(candidate)
    return candidate

async def get_candidate(db: AsyncSession, candidate_id: str) -> Optional[Candidate]:
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.position), selectinload(Candidate.invitation))
        .where(Candidate.id == candidate_id)
    )
    return result.scalar_one_or_none()

async def get_candidates_by_hr_manager(db: AsyncSession, hr_manager_id: str) -> List[Candidate]:
    result = await db.execute(
        select(Candidate)
        .options(selectinload(Candidate.position), selectinload(Candidate.invitation))
        .join(Invitation, Candidate.invitation_id == Invitation.id)
        .where(Invitation.hr_manager_id == hr_manager_id)
        .order_by(Candidate.invited_at.desc())
    )
    return result.scalars().all()

async def update_candidate(db: AsyncSession, candidate_id: str, **kwargs) -> Optional[Candidate]:
    await db.execute(
        update(Candidate).where(Candidate.id == candidate_id).values(**kwargs)
    )
    await db.commit()
    return await get_candidate(db, candidate_id)

# CRUD операции для тестовых сессий
async def create_test_session(db: AsyncSession, token: str, candidate_id: str = None) -> TestSession:
    session = TestSession(
        id=str(uuid.uuid4()),
        token=token,
        candidate_id=candidate_id
    )
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session

async def get_test_session(db: AsyncSession, token: str) -> Optional[TestSession]:
    result = await db.execute(
        select(TestSession).where(TestSession.token == token)
    )
    return result.scalar_one_or_none()

async def update_test_session(db: AsyncSession, token: str, **kwargs) -> Optional[TestSession]:
    await db.execute(
        update(TestSession).where(TestSession.token == token).values(**kwargs)
    )
    await db.commit()
    return await get_test_session(db, token)

# CRUD операции для аудита
async def create_audit_log(
    db: AsyncSession,
    hr_manager_id: str,
    action: str,
    target_type: str,
    target_id: str,
    details: Dict[str, Any] = None
) -> AuditLog:
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        hr_manager_id=hr_manager_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details
    )
    db.add(audit_log)
    await db.commit()
    await db.refresh(audit_log)
    return audit_log

async def get_audit_logs_by_hr_manager(db: AsyncSession, hr_manager_id: str) -> List[AuditLog]:
    result = await db.execute(
        select(AuditLog)
        .where(AuditLog.hr_manager_id == hr_manager_id)
        .order_by(AuditLog.timestamp.desc())
    )
    return result.scalars().all() 