from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole
from app.models.submission import SubmissionStatus


# ── Auth ──

class UserRegister(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    email: EmailStr
    password: str = Field(min_length=6)
    full_name: str = ""
    role: UserRole = UserRole.student
    student_id: Optional[str] = None
    class_name: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: UserRole
    student_id: Optional[str] = None
    class_name: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Assignment ──

class AssignmentCreate(BaseModel):
    title: str
    description: str = ""
    requirements: str = ""
    language: str = "python"
    deadline: Optional[datetime] = None
    class_name: str = ""
    max_score: int = 100


class AssignmentOut(BaseModel):
    id: int
    title: str
    description: str
    requirements: str
    language: str
    deadline: Optional[datetime]
    teacher_id: int
    class_name: str
    max_score: int
    created_at: datetime
    submission_count: int = 0

    model_config = {"from_attributes": True}


# ── Submission ──

class SubmissionCreate(BaseModel):
    assignment_id: int
    code_content: str = ""


class SubmissionOut(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    code_content: str
    file_name: str
    status: SubmissionStatus
    submitted_at: datetime
    student_name: str = ""
    assignment_title: str = ""

    model_config = {"from_attributes": True}


# ── Evaluation ──

class EvaluationOut(BaseModel):
    id: int
    submission_id: int
    total_score: float
    correctness_score: float
    readability_score: float
    architecture_score: float
    style_score: float
    summary: str
    strengths: str
    weaknesses: str
    suggestions: str
    static_analysis: Optional[dict] = None
    evaluated_at: datetime

    model_config = {"from_attributes": True}


class SubmissionDetail(SubmissionOut):
    evaluation: Optional[EvaluationOut] = None


# ── Reports ──

class ScoreDistribution(BaseModel):
    range: str
    count: int


class ClassReport(BaseModel):
    class_name: str
    total_students: int
    total_submissions: int
    average_score: float
    pass_rate: float
    score_distribution: list[ScoreDistribution]
    top_students: list[dict]
    weak_points: list[str]


class StudentReport(BaseModel):
    student_id: int
    student_name: str
    class_name: str
    total_submissions: int
    average_score: float
    best_score: float
    recent_scores: list[dict]
    skill_radar: dict
    improvement_suggestions: list[str]
