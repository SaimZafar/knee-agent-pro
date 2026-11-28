import datetime as dt
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base


class Exam(Base):
    """One uploaded knee MRI exam (three .npy volumes stored on disk under storage/exams/<id>/)."""
    __tablename__ = "exams"
    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    patient_ref: Mapped[str] = mapped_column(String(120), default="")      # anonymised reference only, never a name
    notes: Mapped[str] = mapped_column(Text, default="")
    source: Mapped[str] = mapped_column(String(20), default="upload")      # "upload" | "sample" (synthetic)
    n_slices: Mapped[dict] = mapped_column(JSON, default=dict)             # {plane: slice count}
    reference_labels: Mapped[dict | None] = mapped_column(JSON, nullable=True)   # optional ground truth {task: bool}
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc).replace(tzinfo=None), index=True)
    owner = relationship("User", back_populates="exams")
    analyses = relationship("Analysis", back_populates="exam", cascade="all, delete-orphan", order_by="Analysis.id.desc()")
    messages = relationship("ChatMessage", back_populates="exam", cascade="all, delete-orphan", order_by="ChatMessage.id")
