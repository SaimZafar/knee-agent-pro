"""First-start demo data: demo@knee.ai / demo1234 with one synthetic exam and two analyses (fast, full)."""
from sqlalchemy import select
from ..database import SessionLocal
from ..models import Analysis, User
from ..security import hash_password
from .analysis_service import run_analysis
from .demo_data import synthetic_exam
from .exam_service import create_exam

DEMO_EMAIL, DEMO_PASSWORD = "demo@knee.ai", "demo1234"


def seed_demo():
    db = SessionLocal()
    try:
        if db.scalar(select(User).where(User.email == DEMO_EMAIL)):
            return
        user = User(name="Demo Clinician", email=DEMO_EMAIL, password_hash=hash_password(DEMO_PASSWORD))
        db.add(user); db.commit(); db.refresh(user)
        exam = create_exam(db, user.id, synthetic_exam(7), "Synthetic sample exam", "SYNTHETIC", "Synthetic volumes for demonstration. Not a real MRI.", "sample")
        ids = []
        for mode in ("fast", "full"):
            a = Analysis(exam_id=exam.id, mode=mode, status="queued"); db.add(a); db.commit(); ids.append(a.id)
    finally:
        db.close()
    for i in ids:
        run_analysis(i)
