from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.user import User, UserRole
from app.models.assignment import Assignment
from app.models.submission import Submission, SubmissionStatus
from app.models.evaluation import Evaluation
from app.schemas.schemas import ClassReport, StudentReport, ScoreDistribution


class ReportService:
    def get_class_report(self, db: Session, class_name: str) -> ClassReport:
        students = db.query(User).filter(
            User.role == UserRole.student,
            User.class_name == class_name,
        ).all()
        student_ids = [s.id for s in students]

        submissions = (
            db.query(Submission)
            .join(Evaluation)
            .filter(
                Submission.student_id.in_(student_ids),
                Submission.status == SubmissionStatus.completed,
            )
            .all()
        )

        scores = [s.evaluation.total_score for s in submissions if s.evaluation]
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        pass_rate = round(sum(1 for s in scores if s >= 60) / len(scores) * 100, 1) if scores else 0

        distribution = self._score_distribution(scores)
        top = self._top_students(db, student_ids)
        weak = self._weak_points(submissions)

        return ClassReport(
            class_name=class_name,
            total_students=len(students),
            total_submissions=len(submissions),
            average_score=avg,
            pass_rate=pass_rate,
            score_distribution=distribution,
            top_students=top,
            weak_points=weak,
        )

    def get_student_report(self, db: Session, student_id: int) -> StudentReport:
        student = db.query(User).filter(User.id == student_id).first()
        if not student:
            raise ValueError("学生不存在")

        submissions = (
            db.query(Submission)
            .join(Evaluation)
            .filter(
                Submission.student_id == student_id,
                Submission.status == SubmissionStatus.completed,
            )
            .order_by(Submission.submitted_at.desc())
            .all()
        )

        scores = [s.evaluation.total_score for s in submissions if s.evaluation]
        avg = round(sum(scores) / len(scores), 1) if scores else 0
        best = max(scores) if scores else 0

        recent = []
        for sub in submissions[:10]:
            ev = sub.evaluation
            recent.append({
                "assignment_title": sub.assignment.title if sub.assignment else "",
                "score": ev.total_score if ev else 0,
                "date": sub.submitted_at.isoformat(),
            })

        radar = self._skill_radar(submissions)
        suggestions = self._student_suggestions(submissions)

        return StudentReport(
            student_id=student.id,
            student_name=student.full_name or student.username,
            class_name=student.class_name or "",
            total_submissions=len(submissions),
            average_score=avg,
            best_score=best,
            recent_scores=recent,
            skill_radar=radar,
            improvement_suggestions=suggestions,
        )

    def get_overview(self, db: Session) -> dict:
        total_students = db.query(User).filter(User.role == UserRole.student).count()
        total_teachers = db.query(User).filter(User.role == UserRole.teacher).count()
        total_assignments = db.query(Assignment).count()
        total_submissions = db.query(Submission).count()
        evaluated = db.query(Submission).filter(
            Submission.status == SubmissionStatus.completed
        ).count()

        avg_score = db.query(func.avg(Evaluation.total_score)).scalar() or 0

        classes = (
            db.query(User.class_name)
            .filter(User.role == UserRole.student, User.class_name.isnot(None))
            .distinct()
            .all()
        )
        class_names = [c[0] for c in classes if c[0]]

        return {
            "total_students": total_students,
            "total_teachers": total_teachers,
            "total_assignments": total_assignments,
            "total_submissions": total_submissions,
            "evaluated_count": evaluated,
            "average_score": round(float(avg_score), 1),
            "classes": class_names,
        }

    def _score_distribution(self, scores: list[float]) -> list[ScoreDistribution]:
        ranges = [("0-59", 0, 59), ("60-69", 60, 69), ("70-79", 70, 79),
                  ("80-89", 80, 89), ("90-100", 90, 100)]
        result = []
        for label, lo, hi in ranges:
            count = sum(1 for s in scores if lo <= s <= hi)
            result.append(ScoreDistribution(range=label, count=count))
        return result

    def _top_students(self, db: Session, student_ids: list[int]) -> list[dict]:
        if not student_ids:
            return []
        rows = (
            db.query(
                User.full_name,
                User.username,
                func.avg(Evaluation.total_score).label("avg_score"),
                func.count(Submission.id).label("count"),
            )
            .join(Submission, Submission.student_id == User.id)
            .join(Evaluation)
            .filter(User.id.in_(student_ids))
            .group_by(User.id)
            .order_by(func.avg(Evaluation.total_score).desc())
            .limit(5)
            .all()
        )
        return [
            {"name": r.full_name or r.username, "avg_score": round(float(r.avg_score), 1), "submissions": r.count}
            for r in rows
        ]

    def _weak_points(self, submissions: list[Submission]) -> list[str]:
        if not submissions:
            return ["暂无数据"]
        dims = {"correctness_score": "代码正确性", "readability_score": "代码可读性",
                "architecture_score": "架构设计", "style_score": "代码规范"}
        avgs = {}
        for key, label in dims.items():
            vals = [getattr(s.evaluation, key) for s in submissions if s.evaluation]
            avgs[label] = sum(vals) / len(vals) if vals else 0
        sorted_dims = sorted(avgs.items(), key=lambda x: x[1])
        return [f"{label}（平均 {round(score, 1)}/25 分）" for label, score in sorted_dims[:3]]

    def _skill_radar(self, submissions: list[Submission]) -> dict:
        if not submissions:
            return {"正确性": 0, "可读性": 0, "架构设计": 0, "代码规范": 0}
        dims = {
            "正确性": "correctness_score",
            "可读性": "readability_score",
            "架构设计": "architecture_score",
            "代码规范": "style_score",
        }
        result = {}
        for label, attr in dims.items():
            vals = [getattr(s.evaluation, attr) for s in submissions if s.evaluation]
            result[label] = round(sum(vals) / len(vals), 1) if vals else 0
        return result

    def _student_suggestions(self, submissions: list[Submission]) -> list[str]:
        radar = self._skill_radar(submissions)
        suggestions = []
        mapping = {
            "正确性": "加强算法逻辑训练，多做编程练习",
            "可读性": "学习命名规范和代码格式化工具",
            "架构设计": "学习设计模式，练习模块化编程",
            "代码规范": "遵循 PEP8 规范，增加代码注释",
        }
        for dim, score in sorted(radar.items(), key=lambda x: x[1]):
            if score < 18:
                suggestions.append(f"{dim}较弱（{score}/25）：{mapping[dim]}")
        if not suggestions:
            suggestions.append("各维度表现均衡，继续保持！")
        return suggestions
