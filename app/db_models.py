from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Text
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
from datetime import datetime

Base = declarative_base()

def utcnow():
    return datetime.utcnow()

class HRManager(Base):
    __tablename__ = 'hr_managers'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    department = Column(String, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    
    invitations = relationship('Invitation', back_populates='hr_manager')

class Position(Base):
    __tablename__ = 'positions'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    department = Column(String, nullable=False)
    description = Column(Text)
    requirements = Column(Text)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    
    invitations = relationship('Invitation', back_populates='position')

class Invitation(Base):
    __tablename__ = 'invitations'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    candidate_email = Column(String, nullable=False)
    candidate_name = Column(String)
    position_id = Column(String, ForeignKey('positions.id'), nullable=False)
    hr_manager_id = Column(String, ForeignKey('hr_managers.id'), nullable=False)
    token = Column(String, unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    status = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    sent_via = Column(String, nullable=False)
    telegram_username = Column(String)
    
    position = relationship('Position', back_populates='invitations')
    hr_manager = relationship('HRManager', back_populates='invitations')
    candidates = relationship('Candidate', back_populates='invitation')

class Candidate(Base):
    __tablename__ = 'candidates'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    position_id = Column(String, ForeignKey('positions.id'), nullable=False)
    invitation_id = Column(String, ForeignKey('invitations.id'), nullable=False)
    status = Column(String, nullable=False)
    invited_at = Column(DateTime, default=utcnow, nullable=False)
    consciousness_type = Column(String)
    archetype = Column(String)
    score = Column(Integer)
    glyph = Column(String)
    test_duration = Column(Integer)
    test_completed_at = Column(DateTime)
    soft_skills = Column(Text)
    behavioral_profile = Column(Text)
    hr_notes = Column(Text)
    
    invitation = relationship('Invitation', back_populates='candidates')

class AuditLog(Base):
    __tablename__ = 'audit_log'
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    hr_manager_id = Column(String, nullable=False)
    action = Column(String, nullable=False)
    target_type = Column(String, nullable=False)
    target_id = Column(String, nullable=False)
    details = Column(Text)
    timestamp = Column(DateTime, default=utcnow, nullable=False) 