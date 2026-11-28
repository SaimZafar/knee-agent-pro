import datetime as dt
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..database import Base


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[int] = mapped_column(primary_key=True)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id"), index=True)
    role: Mapped[str] = mapped_column(String(10))                          # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(12), default="")            # "llm" | "rules" for assistant messages
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, default=lambda: dt.datetime.now(dt.timezone.utc).replace(tzinfo=None))
    exam = relationship("Exam", back_populates="messages")
