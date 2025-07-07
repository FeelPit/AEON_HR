from typing import List, Optional, Dict, Any
from pydantic import BaseModel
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

class Answer(BaseModel):
    id: int
    text: str

class Question(BaseModel):
    id: int
    text: str
    answers: List[Answer]

class Test(BaseModel):
    id: int
    title: str
    questions: List[Question]

class UserAnswer(BaseModel):
    question_id: int
    answer_id: int

class Result(BaseModel):
    id: int
    test_id: int
    score: int
    details: Optional[str] = None

# Новые модели для админки
class HRManager(BaseModel):
    id: str
    name: str
    email: str
    department: str
    created_at: datetime
    is_active: bool = True

class Position(BaseModel):
    id: str
    title: str
    department: str
    description: Optional[str] = None
    requirements: Optional[str] = None
    created_at: datetime

class Invitation(BaseModel):
    id: str
    candidate_email: str
    candidate_name: Optional[str] = None
    position_id: str
    hr_manager_id: str
    token: str
    status: InvitationStatus
    expires_at: datetime
    created_at: datetime
    sent_via: str  # "email", "telegram", "link"
    telegram_username: Optional[str] = None

class Candidate(BaseModel):
    id: str
    name: str
    email: str
    position_id: str
    invitation_id: str
    status: CandidateStatus
    consciousness_type: Optional[ConsciousnessType] = None
    archetype: Optional[str] = None
    score: Optional[int] = None
    glyph: Optional[str] = None
    test_duration: Optional[int] = None  # в минутах
    test_completed_at: Optional[datetime] = None
    invited_at: datetime
    hr_notes: Optional[str] = None
    soft_skills: Optional[Dict[str, Any]] = None
    behavioral_profile: Optional[Dict[str, Any]] = None

class TestSession(BaseModel):
    token: str
    candidate_id: Optional[str] = None
    answers: List[Dict[str, Any]]
    questions_asked: List[str]
    created_at: datetime
    completed: bool
    completed_at: Optional[datetime] = None
    consciousness_type: Optional[ConsciousnessType] = None
    archetype: Optional[str] = None
    score: Optional[int] = None
    glyph: Optional[str] = None
    test_duration: Optional[int] = None

class AuditLog(BaseModel):
    id: str
    hr_manager_id: str
    action: str
    target_type: str  # "candidate", "invitation", "session"
    target_id: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime

class Department(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    hr_manager_ids: List[str]
    created_at: datetime