from sqlalchemy.future import select
from sqlalchemy import update
from app.db_models import HRManager, Position, Invitation, Candidate, AuditLog
from app.db import AsyncSessionLocal
from datetime import datetime, timezone, timedelta
import uuid

# HRManager
async def create_hr_manager(name: str, email: str, department: str):
    async with AsyncSessionLocal() as session:
        hr = HRManager(
            id=str(uuid.uuid4()),
            name=name,
            email=email,
            department=department,
            created_at=datetime.now(timezone.utc)
        )
        session.add(hr)
        await session.commit()
        return hr

async def get_hr_manager(hr_manager_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRManager).where(HRManager.id == hr_manager_id))
        return result.scalar_one_or_none()

async def get_hr_managers():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(HRManager).order_by(HRManager.created_at.desc()))
        return result.scalars().all()

# Position
async def create_position(title: str, department: str, description: str = None, requirements: str = None):
    async with AsyncSessionLocal() as session:
        pos = Position(
            id=str(uuid.uuid4()),
            title=title,
            department=department,
            description=description,
            requirements=requirements,
            created_at=datetime.now(timezone.utc)
        )
        session.add(pos)
        await session.commit()
        return pos

async def get_position(position_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Position).where(Position.id == position_id))
        return result.scalar_one_or_none()

async def get_positions():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Position).order_by(Position.created_at.desc()))
        return result.scalars().all()

# Invitation
async def create_invitation(candidate_email: str, position_id: str, hr_manager_id: str, candidate_name: str = None, expires_in_days: int = 7, sent_via: str = "email", telegram_username: str = None):
    async with AsyncSessionLocal() as session:
        now = datetime.now(timezone.utc)
        invitation = Invitation(
            id=str(uuid.uuid4()),
            candidate_email=candidate_email,
            candidate_name=candidate_name,
            position_id=position_id,
            hr_manager_id=hr_manager_id,
            token=str(uuid.uuid4()),
            status="SENT",
            expires_at=now + timedelta(days=expires_in_days),
            created_at=now,
            sent_via=sent_via,
            telegram_username=telegram_username
        )
        session.add(invitation)
        await session.commit()
        return invitation

async def get_invitation(invitation_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Invitation).where(Invitation.id == invitation_id))
        return result.scalar_one_or_none()

async def get_invitation_by_token(token: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Invitation).where(Invitation.token == token))
        return result.scalar_one_or_none()

async def get_invitations():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Invitation).order_by(Invitation.created_at.desc()))
        return result.scalars().all()

async def update_invitation_status(invitation_id: str, status: str):
    async with AsyncSessionLocal() as session:
        await session.execute(update(Invitation).where(Invitation.id == invitation_id).values(status=status))
        await session.commit()

# Candidate
async def create_candidate(name: str, email: str, position_id: str, invitation_id: str):
    async with AsyncSessionLocal() as session:
        candidate = Candidate(
            id=str(uuid.uuid4()),
            name=name,
            email=email,
            position_id=position_id,
            invitation_id=invitation_id,
            status="INVITED",
            invited_at=datetime.now(timezone.utc)
        )
        session.add(candidate)
        await session.commit()
        return candidate

async def get_candidate(candidate_id: str):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Candidate).where(Candidate.id == candidate_id))
        return result.scalar_one_or_none()

async def get_candidates():
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Candidate).order_by(Candidate.invited_at.desc()))
        return result.scalars().all()

async def update_candidate_status(candidate_id: str, status: str, notes: str = None):
    async with AsyncSessionLocal() as session:
        await session.execute(update(Candidate).where(Candidate.id == candidate_id).values(status=status, hr_notes=notes))
        await session.commit()

# AuditLog
async def log_audit(hr_manager_id: str, action: str, target_type: str, target_id: str, details: str = None):
    async with AsyncSessionLocal() as session:
        log = AuditLog(
            id=str(uuid.uuid4()),
            hr_manager_id=hr_manager_id,
            action=action,
            target_type=target_type,
            target_id=target_id,
            details=details,
            timestamp=datetime.now(timezone.utc)
        )
        session.add(log)
        await session.commit()
        return log

async def get_audit_log(limit: int = 100):
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(AuditLog).order_by(AuditLog.timestamp.desc()).limit(limit))
        return result.scalars().all() 