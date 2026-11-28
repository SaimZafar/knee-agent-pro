from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from ..config import get_settings
from ..database import engine as db_engine, get_db
from ..deps import current_user
from ..ml.common import TASKS
from ..models import Analysis, Exam, User
from ..schemas import KBDoc, StatsOut, StatusOut
from ..services import engine as eng
from ..services.exam_service import summarize

router = APIRouter(prefix="/api", tags=["system"])


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/system/status", response_model=StatusOut)
def status():
    s, e = get_settings(), eng.engine()
    return StatusOut(app=s.app_name, version=s.version, backend=e.name, demo=e.demo, folds=list(e.folds), llm_configured=eng.llm() is not None,
                     llm_model=s.llm_model if eng.llm() else None, kb_notes=len(eng.kb().docs), database=db_engine.dialect.name, performance=e.performance)


@router.get("/kb", response_model=list[KBDoc])
def kb_list(user: User = Depends(current_user)):
    return [KBDoc(**d) for d in eng.kb().docs]


@router.get("/kb/search", response_model=list[KBDoc])
def kb_search(q: str = Query(..., min_length=1, max_length=200), user: User = Depends(current_user)):
    return [KBDoc(id=h["id"], title=h["title"], source=h["source"], text=h["snippet"], score=h["score"]) for h in eng.kb().search(q, k=5)]


@router.get("/stats", response_model=StatsOut)
def stats(user: User = Depends(current_user), db: Session = Depends(get_db)):
    exams = db.scalar(select(func.count()).select_from(Exam).where(Exam.owner_id == user.id)) or 0
    samples = db.scalar(select(func.count()).select_from(Exam).where(Exam.owner_id == user.id, Exam.source == "sample")) or 0
    done = list(db.scalars(select(Analysis).join(Exam).where(Exam.owner_id == user.id, Analysis.status == "done").order_by(Analysis.id.desc())))
    latest_per_exam = {}
    for a in done:
        latest_per_exam.setdefault(a.exam_id, a)                                  # newest finished analysis per exam
    probs = {t: [a.result["probabilities"][t] for a in latest_per_exam.values()] for t in TASKS}
    full = [a for a in latest_per_exam.values() if a.result.get("calls_reliable")]
    lat = [a.latency_ms for a in done if a.latency_ms is not None]
    return StatsOut(exams=exams, analyses=len(done), sample_exams=samples, avg_latency_ms=round(sum(lat) / len(lat), 1) if lat else None,
                    uncertain_results=sum(any(a.result["uncertain"].values()) for a in latest_per_exam.values()),
                    mean_probability={t: round(sum(v) / len(v), 3) if v else None for t, v in probs.items()},
                    positive_rate_full_mode={t: round(sum(a.result["calls"][t] for a in full) / len(full), 3) if full else None for t in TASKS},
                    recent=[{**summarize(a).model_dump(mode="json"), "exam_title": a.exam.title} for a in done[:6]])
