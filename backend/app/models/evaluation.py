from datetime import datetime

from sqlalchemy import DateTime, Integer, Text, ForeignKey, Float, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Evaluation(Base):
    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    submission_id: Mapped[int] = mapped_column(Integer, ForeignKey("submissions.id"), unique=True)

    total_score: Mapped[float] = mapped_column(Float, default=0)
    correctness_score: Mapped[float] = mapped_column(Float, default=0)
    readability_score: Mapped[float] = mapped_column(Float, default=0)
    architecture_score: Mapped[float] = mapped_column(Float, default=0)
    style_score: Mapped[float] = mapped_column(Float, default=0)

    summary: Mapped[str] = mapped_column(Text, default="")
    strengths: Mapped[str] = mapped_column(Text, default="")
    weaknesses: Mapped[str] = mapped_column(Text, default="")
    suggestions: Mapped[str] = mapped_column(Text, default="")
    static_analysis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    llm_raw_response: Mapped[str] = mapped_column(Text, default="")

    evaluated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    submission: Mapped["Submission"] = relationship("Submission", back_populates="evaluation")
