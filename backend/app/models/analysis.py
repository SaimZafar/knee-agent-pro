import datetime as dt
from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base


class Analysis(Base):
    """One classifier + agent run on an exam. Runs in the background: queued -> running -> done | failed."""
    __tablename__ = "analyses"
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    mode: Mapped[str] = mapped_column(String(10))
    status: Mapped[str] = mapped_column(String(10), default="queued", index=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)       # full engine output (probabilities, contributions, ...)
    report_text: Mapped[str] = mapped_column(Text, default="")
    report_source: Mapped[str] = mapped_column(String(12), default="")     # "llm" | "template"
    trace: Mapped[list] = mapped_column(JSON, default=list)                # agent tool calls
    rejected_numbers: Mapped[list] = mapped_column(JSON, default=list)     # numbers in LLM text that no tool returned
    backend: Mapped[str] = mapped_column(String(40), default="")
    demo: Mapped[bool] = mapped_column(Boolean, default=False)
    latency_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc).replace(tzinfo=None))
    finished_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)
    exam = relationship("Exam", back_populates="analyses")
