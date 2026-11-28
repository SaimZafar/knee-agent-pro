from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import owned_exam
from ..models import ChatMessage, Exam
from ..schemas import ChatIn, ChatMessageOut, ChatReply
from ..services.analysis_service import chat_turn

router = APIRouter(prefix="/api/exams/{exam_id}/chat", tags=["chat"])


@router.get("", response_model=list[ChatMessageOut])
def history(exam: Exam = Depends(owned_exam)):
    return exam.messages


@router.post("", response_model=ChatReply)
def ask(body: ChatIn, exam: Exam = Depends(owned_exam), db: Session = Depends(get_db)):
    out = chat_turn(db, exam, body.message.strip())                 # history is read before the new message is stored
    u = ChatMessage(exam_id=exam.id, role="user", content=body.message.strip())
    a = ChatMessage(exam_id=exam.id, role="assistant", content=out.text, source="rules" if out.source != "llm" else "llm")
    db.add_all([u, a]); db.commit(); db.refresh(u); db.refresh(a)
    return ChatReply(user=u, assistant=a, trace=out.trace)


@router.delete("", status_code=204)
def clear(exam: Exam = Depends(owned_exam), db: Session = Depends(get_db)):
    for m in list(exam.messages):
        db.delete(m)
    db.commit()
    return Response(status_code=204)
