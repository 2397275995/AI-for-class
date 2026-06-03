import os
import aiofiles
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, SessionLocal
from app.models.user import User, UserRole
from app.models.assignment import Assignment
from app.models.submission import Submission, SubmissionStatus
from app.schemas.schemas import SubmissionCreate, SubmissionOut, SubmissionDetail, EvaluationOut
from app.utils.auth import get_current_user, require_role
from app.services.evaluation_service import EvaluationService
from app.services.llm_evaluator import LLMEvaluator
from app.services.llm_errors import LLMNotConfiguredError, LLMEvaluationError

router = APIRouter(prefix="/submissions", tags=["作业提交"])
settings = get_settings()
eval_service = EvaluationService()


@router.post("", response_model=SubmissionOut)
async def submit_code(
    data: SubmissionCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.student)),
):
    assignment = db.query(Assignment).filter(Assignment.id == data.assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")
    if not data.code_content.strip():
        raise HTTPException(status_code=400, detail="代码内容不能为空")
    if not LLMEvaluator.is_configured():
        raise HTTPException(status_code=503, detail="未配置大模型 API，请在 backend/.env 设置 LLM_API_KEY")

    submission = Submission(
        assignment_id=data.assignment_id,
        student_id=current_user.id,
        code_content=data.code_content,
        file_name="code.txt",
        status=SubmissionStatus.pending,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    background_tasks.add_task(_run_evaluation, submission.id)
    return _to_out(submission, current_user, assignment)


@router.post("/upload", response_model=SubmissionOut)
async def submit_file(
    background_tasks: BackgroundTasks,
    assignment_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.student)),
):
    assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=404, detail="作业不存在")

    content = await file.read()
    if len(content) > settings.max_upload_size:
        raise HTTPException(status_code=400, detail="文件过大")
    if not LLMEvaluator.is_configured():
        raise HTTPException(status_code=503, detail="未配置大模型 API，请在 backend/.env 设置 LLM_API_KEY")

    code_content = content.decode("utf-8", errors="ignore")
    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, f"{current_user.id}_{assignment_id}_{file.filename}")

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    submission = Submission(
        assignment_id=assignment_id,
        student_id=current_user.id,
        code_content=code_content,
        file_name=file.filename or "upload.py",
        file_path=file_path,
        status=SubmissionStatus.pending,
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    background_tasks.add_task(_run_evaluation, submission.id)
    return _to_out(submission, current_user, assignment)


@router.get("", response_model=list[SubmissionOut])
def list_submissions(
    assignment_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Submission)
    if current_user.role == UserRole.student:
        query = query.filter(Submission.student_id == current_user.id)
    if assignment_id:
        query = query.filter(Submission.assignment_id == assignment_id)
    submissions = query.order_by(Submission.submitted_at.desc()).all()
    result = []
    for s in submissions:
        student = db.query(User).filter(User.id == s.student_id).first()
        assignment = db.query(Assignment).filter(Assignment.id == s.assignment_id).first()
        result.append(_to_out(s, student, assignment))
    return result


@router.get("/{submission_id}", response_model=SubmissionDetail)
def get_submission(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="提交记录不存在")
    if current_user.role == UserRole.student and submission.student_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权查看")

    student = db.query(User).filter(User.id == submission.student_id).first()
    assignment = db.query(Assignment).filter(Assignment.id == submission.assignment_id).first()
    out = SubmissionDetail(**_to_out(submission, student, assignment).model_dump())
    if submission.evaluation:
        out.evaluation = EvaluationOut.model_validate(submission.evaluation)
    return out


@router.post("/{submission_id}/evaluate", response_model=EvaluationOut)
async def trigger_evaluate(
    submission_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(UserRole.teacher, UserRole.admin)),
):
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="提交记录不存在")
    try:
        evaluation = await eval_service.evaluate_submission(db, submission)
    except LLMNotConfiguredError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except LLMEvaluationError as e:
        raise HTTPException(status_code=502, detail=str(e))
    return EvaluationOut.model_validate(evaluation)


async def _run_evaluation(submission_id: int):
    db = SessionLocal()
    try:
        submission = db.query(Submission).filter(Submission.id == submission_id).first()
        if submission:
            await eval_service.evaluate_submission(db, submission)
    except (LLMNotConfiguredError, LLMEvaluationError):
        pass
    finally:
        db.close()


def _to_out(submission: Submission, student: User | None, assignment: Assignment | None) -> SubmissionOut:
    return SubmissionOut(
        id=submission.id,
        assignment_id=submission.assignment_id,
        student_id=submission.student_id,
        code_content=submission.code_content,
        file_name=submission.file_name,
        status=submission.status,
        submitted_at=submission.submitted_at,
        student_name=(student.full_name or student.username) if student else "",
        assignment_title=assignment.title if assignment else "",
    )
