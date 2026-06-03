from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User, UserRole
from app.schemas.schemas import ClassReport, StudentReport
from app.services.report_service import ReportService
from app.utils.auth import get_current_user, require_role

router = APIRouter(prefix="/reports", tags=["报表统计"])
report_service = ReportService()


@router.get("/overview")
def get_overview(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.teacher, UserRole.admin)),
):
    return report_service.get_overview(db)


@router.get("/class/{class_name}", response_model=ClassReport)
def get_class_report(
    class_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.teacher, UserRole.admin)),
):
    return report_service.get_class_report(db, class_name)


@router.get("/student/{student_id}", response_model=StudentReport)
def get_student_report(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role == UserRole.student and current_user.id != student_id:
        raise HTTPException(status_code=403, detail="无权查看")
    try:
        return report_service.get_student_report(db, student_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/my", response_model=StudentReport)
def get_my_report(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.student)),
):
    return report_service.get_student_report(db, current_user.id)
