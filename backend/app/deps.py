"""FastAPI dependencies: current user and 'exam owned by current user'."""
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from .database import get_db
from .models import Exam, User
from .security import decode_token

bearer = HTTPBearer(auto_error=False)


def current_user(cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)) -> User:
    uid = decode_token(cred.credentials) if cred else None
    user = db.get(User, uid) if uid else None
    if not user:
        raise HTTPException(401, "Not authenticated")
    return user


def owned_exam(exam_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Exam:
    exam = db.get(Exam, exam_id)
    if not exam or exam.owner_id != user.id:
        raise HTTPException(404, "Exam not found")
    return exam
