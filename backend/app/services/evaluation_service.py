from sqlalchemy.orm import Session

from app.models.submission import Submission, SubmissionStatus
from app.models.evaluation import Evaluation
from app.services.code_analyzer import CodeAnalyzer
from app.services.llm_evaluator import LLMEvaluator
from app.services.llm_errors import LLMNotConfiguredError, LLMEvaluationError


class EvaluationService:
    def __init__(self):
        self.analyzer = CodeAnalyzer()
        self.llm = LLMEvaluator()

    async def evaluate_submission(self, db: Session, submission: Submission) -> Evaluation:
        submission.status = SubmissionStatus.evaluating
        db.commit()

        assignment = submission.assignment
        code = submission.code_content
        language = assignment.language if assignment else "python"

        static_result = self.analyzer.analyze(code, language)

        try:
            eval_data = await self.llm.evaluate(
                code=code,
                title=assignment.title if assignment else "",
                requirements=assignment.requirements if assignment else "",
                language=language,
                static_result=static_result,
            )
        except (LLMNotConfiguredError, LLMEvaluationError) as e:
            submission.status = SubmissionStatus.failed
            db.commit()
            raise

        static_dict = static_result.to_dict()
        if "requirement_report" in eval_data:
            static_dict["requirement_report"] = eval_data.pop("requirement_report")
        if "evaluation_mode" in eval_data:
            static_dict["evaluation_mode"] = eval_data.pop("evaluation_mode")
        if "llm_model" in eval_data:
            static_dict["llm_model"] = eval_data.pop("llm_model")

        existing = db.query(Evaluation).filter(
            Evaluation.submission_id == submission.id
        ).first()

        if existing:
            evaluation = existing
        else:
            evaluation = Evaluation(submission_id=submission.id)
            db.add(evaluation)

        evaluation.correctness_score = eval_data.get("correctness_score", 0)
        evaluation.readability_score = eval_data.get("readability_score", 0)
        evaluation.architecture_score = eval_data.get("architecture_score", 0)
        evaluation.style_score = eval_data.get("style_score", 0)
        evaluation.total_score = eval_data.get("total_score", 0)
        evaluation.summary = eval_data.get("summary", "")
        evaluation.strengths = eval_data.get("strengths", "")
        evaluation.weaknesses = eval_data.get("weaknesses", "")
        evaluation.suggestions = eval_data.get("suggestions", "")
        evaluation.static_analysis = static_dict
        evaluation.llm_raw_response = eval_data.get("llm_raw_response", "")

        submission.status = SubmissionStatus.completed
        db.commit()
        db.refresh(evaluation)
        return evaluation
