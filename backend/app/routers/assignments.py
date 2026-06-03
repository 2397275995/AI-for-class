from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models.user import User, UserRole
from app.models.assignment import Assignment
from app.models.submission import Submission
from app.schemas.schemas import AssignmentCreate, AssignmentOut
from app.utils.auth import get_current_user, require_role

router = APIRouter(prefix="/assignments", tags=["作业管理"])


@router.post("", response_model=AssignmentOut)
def create_assignment(
    data: AssignmentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.teacher, UserRole.admin)),
):
    assignment = Assignment(
        title=data.title,
        description=data.description,
        requirements=data.requirements,
        language=data.language,
        deadline=data.deadline,
        class_name=data.class_name,
        max_score=data.max_score,
        teacher_id=current_user.id,
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    return _to_out(assignment, 0)


@router.get("", response_model=list[AssignmentOut])
def list_assignments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Assignment)
    if current_user.role == UserRole.student and current_user.class_name:
        query = query.filter(
            (Assignment.class_name == current_user.class_name) | (Assignment.class_name == "")
        )
    assignments = query.order_by(Assignment.created_at.desc()).all()
    return [_to_out(a, _count_submissions(db, a.id)) for a in assignments]


@router.get("/{assignment_id}", response_model=AssignmentOut)
def get_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    return _to_out(assignment, _count_submissions(db, assignment.id))


@router.delete("/{assignment_id}")
def delete_assignment(
    assignment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.teacher, UserRole.admin)),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    if assignment.teacher_id != current_user.id and current_user.role != UserRole.admin:
        raise HTTPException(status_code=403, detail="无权删除")
    db.delete(assignment)
    db.commit()
    return {"message": "已删除"}


def _count_submissions(db: Session, assignment_id: int) -> int:
    return db.query(func.count(Submission.id)).filter(
        Submission.assignment_id == assignment_id
    ).scalar() or 0


def _to_out(assignment: Assignment, count: int) -> AssignmentOut:
    return AssignmentOut(
        id=assignment.id,
        title=assignment.title,
        description=assignment.description,
        requirements=assignment.requirements,
        language=assignment.language,
        deadline=assignment.deadline,
        teacher_id=assignment.teacher_id,
        class_name=assignment.class_name,
        max_score=assignment.max_score,
        created_at=assignment.created_at,
        submission_count=count,
    )
