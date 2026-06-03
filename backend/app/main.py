from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import engine, Base, SessionLocal
from app.models import User, Assignment, Submission, Evaluation  # noqa: F401
from app.models.user import UserRole
from app.models.assignment import Assignment as AssignmentModel
from app.utils.auth import hash_password
from app.routers import auth, assignments, submissions, reports
from app.services.llm_evaluator import LLMEvaluator

settings = get_settings()


def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(User).first():
            return

        teacher = User(
            username="teacher",
            email="teacher@example.com",
            hashed_password=hash_password("123456"),
            full_name="张老师",
            role=UserRole.teacher,
        )
        students = [
            User(
                username=f"student{i}",
                email=f"student{i}@example.com",
                hashed_password=hash_password("123456"),
                full_name=f"学生{i}",
                role=UserRole.student,
                student_id=f"2024{i:03d}",
                class_name="软件工程2401",
            )
            for i in range(1, 6)
        ]
        db.add(teacher)
        for s in students:
            db.add(s)
        db.commit()
        db.refresh(teacher)

        demo_assignments = [
            AssignmentModel(
                title="Python 计算器实现",
                description="实现一个简单的命令行计算器，支持加减乘除运算",
                requirements="1. 使用函数封装四则运算\n2. 支持用户输入\n3. 包含异常处理\n4. 添加适当注释",
                language="python",
                class_name="软件工程2401",
                teacher_id=teacher.id,
            ),
            AssignmentModel(
                title="学生信息管理系统",
                description="设计一个学生信息管理的面向对象程序",
                requirements="1. 定义 Student 类\n2. 实现增删改查功能\n3. 数据持久化到文件\n4. 包含单元测试",
                language="python",
                class_name="软件工程2401",
                teacher_id=teacher.id,
            ),
        ]
        for a in demo_assignments:
            db.add(a)
        db.commit()
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    seed_demo_data()
    yield


app = FastAPI(
    title=settings.app_name,
    description="基于大模型技术的软件实训教学结果检查评价与报表系统",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(assignments.router, prefix="/api")
app.include_router(submissions.router, prefix="/api")
app.include_router(reports.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}


@app.get("/api/system/llm-status")
def llm_status():
    return {
        "configured": LLMEvaluator.is_configured(),
        "model": settings.llm_model,
        "base_url": settings.llm_base_url,
        "message": "大模型已就绪" if LLMEvaluator.is_configured() else "请在 backend/.env 配置 LLM_API_KEY",
    }
