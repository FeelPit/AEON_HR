from sqlalchemy import Column, String, DateTime, Integer, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from datetime import datetime
from enum import Enum

class TestStatus(str, Enum):
    PENDING = "Ожидает"
    COMPLETED = "Прошёл"
    EXPIRED = "Просрочен"
    ERROR = "Ошибка"

class ConsciousnessType(str, Enum):
    C1 = "C1"
    C2 = "C2"
    C3 = "C3"
    C4 = "C4"
    C5 = "C5"
    C6 = "C6"
    C7 = "C7"
    C8 = "C8"
    C9 = "C9"
    C10 = "C10"
    C11 = "C11"
    C12 = "C12"

class InvitationStatus(str, Enum):
    SENT = "Отправлено"
    ACCEPTED = "Принято"
    DECLINED = "Отклонено"
    EXPIRED = "Истекло"

class CandidateStatus(str, Enum):
    INVITED = "Приглашён"
    NOT_SUITABLE = "Не подходит"
    HIRED = "Нанят"
    REJECTED = "Отклонён"

class HRManager(Base):
    __tablename__ = "hr_managers"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    department = Column(String, nullable=False)
    created_at = Column(DateTime, default=func.now())
    is_active = Column(Boolean, default=True)
    
    # Отношения
    invitations = relationship("Invitation", back_populates="hr_manager")
    audit_logs = relationship("AuditLog", back_populates="hr_manager")

class Position(Base):
    __tablename__ = "positions"
    
    id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    department = Column(String, nullable=False)
    description = Column(Text)
    requirements = Column(Text)
    created_at = Column(DateTime, default=func.now())
    
    # Отношения
    invitations = relationship("Invitation", back_populates="position")
    candidates = relationship("Candidate", back_populates="position")

class Invitation(Base):
    __tablename__ = "invitations"
    
    id = Column(String, primary_key=True)
    candidate_email = Column(String, nullable=False)
    candidate_name = Column(String)
    position_id = Column(String, ForeignKey("positions.id"), nullable=False)
    hr_manager_id = Column(String, ForeignKey("hr_managers.id"), nullable=False)
    token = Column(String, unique=True, nullable=False)
    status = Column(String, nullable=False, default=InvitationStatus.SENT)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=func.now())
    sent_via = Column(String, nullable=False)  # "email", "telegram", "link"
    telegram_username = Column(String)
    
    # Отношения
    position = relationship("Position", back_populates="invitations")
    hr_manager = relationship("HRManager", back_populates="invitations")
    candidates = relationship("Candidate", back_populates="invitation")

class Candidate(Base):
    __tablename__ = "candidates"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    position_id = Column(String, ForeignKey("positions.id"), nullable=False)
    invitation_id = Column(String, ForeignKey("invitations.id"), nullable=False)
    status = Column(String, nullable=False, default=CandidateStatus.INVITED)
    consciousness_type = Column(String)
    archetype = Column(String)
    score = Column(Integer)
    glyph = Column(String)
    test_duration = Column(Integer)  # в минутах
    test_completed_at = Column(DateTime)
    invited_at = Column(DateTime, default=func.now())
    hr_notes = Column(Text)
    soft_skills = Column(JSON)
    behavioral_profile = Column(JSON)
    
    # Отношения
    position = relationship("Position", back_populates="candidates")
    invitation = relationship("Invitation", back_populates="candidates")

class TestSession(Base):
    __tablename__ = "test_sessions"
    
    id = Column(String, primary_key=True)
    token = Column(String, unique=True, nullable=False)
    candidate_id = Column(String, ForeignKey("candidates.id"))
    candidate = Column(String)  # Имя кандидата
    position = Column(String)   # Название позиции
    answers = Column(JSON)
    questions_asked = Column(JSON)
    created_at = Column(DateTime, default=func.now())
    completed = Column(Boolean, default=False)
    completed_at = Column(DateTime)
    consciousness_type = Column(String)
    archetype = Column(String)
    score = Column(Integer)
    glyph = Column(String)
    test_duration = Column(Integer)  # в минутах

class AuditLog(Base):
    __tablename__ = "audit_log"
    
    id = Column(String, primary_key=True)
    hr_manager_id = Column(String, ForeignKey("hr_managers.id"), nullable=False)
    action = Column(String, nullable=False)
    target_type = Column(String, nullable=False)  # "candidate", "invitation", "session"
    target_id = Column(String, nullable=False)
    details = Column(JSON)
    timestamp = Column(DateTime, default=func.now())
    
    # Отношения
    hr_manager = relationship("HRManager", back_populates="audit_logs") 