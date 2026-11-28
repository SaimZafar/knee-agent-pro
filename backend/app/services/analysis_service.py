"""Runs an analysis (classifier + agent report) in the background and builds agent sessions for chat."""
import datetime as dt
import numpy as np
from sqlalchemy.orm import Session as DBSession
from ..database import SessionLocal
from ..ml.agent import SYSTEM_PROMPT, Session, run_agent
from ..models import Analysis, Exam
from . import engine as eng, storage

CHAT_HISTORY_LIMIT = 12


def _now():
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


def run_analysis(analysis_id: int):
    """Background task: own DB session, never raises."""
    db = SessionLocal()
    try:
        a = db.get(Analysis, analysis_id)
        if not a:
            return
        a.status = "running"; db.commit()
        try:
            engine, kb, llm = eng.engine(), eng.kb(), eng.llm()
            vols = engine.validate(storage.load_exam(a.exam_id))
            with eng.LOCK:
                session = Session(engine, kb, vols=vols); session.last_mode = a.mode
                out = run_agent(session, f"Analyze this exam in {a.mode} mode: run the classifier, explain the evidence for each label, "
                                         "check the background notes, and write the report.", llm, report=True)
                if not session.results:
                    session.results[a.mode] = engine.predict(vols, a.mode); session.last_mode = a.mode
                result = session.results[session.last_mode]
            a.mode, a.result, a.report_text = result["mode"], result, out.text
            a.report_source = "template" if out.used_fallback else "llm"
            a.trace, a.rejected_numbers = out.trace, out.ungrounded
            a.backend, a.demo, a.latency_ms, a.status = result["backend"], bool(result["demo"]), result["latency_ms"], "done"
        except Exception as e:                       # surface the problem in the UI instead of a stuck "running"
            a.status, a.error = "failed", f"{type(e).__name__}: {e}"
        a.finished_at = _now(); db.commit()
    finally:
        db.close()


def chat_session(db: DBSession, exam: Exam) -> Session:
    """Rebuild an agent session from stored data: volumes, latest done analysis per mode, and recent chat turns."""
    engine = eng.engine()
    s = Session(engine, eng.kb(), vols=engine.validate(storage.load_exam(exam.id)))
    done = [a for a in exam.analyses if a.status == "done" and a.result]       # newest first
    for a in reversed(done):
        s.results[a.mode] = a.result; s.last_mode = a.mode
    if done:
        s.last_mode = done[0].mode
    history = [{"role": m.role, "content": m.content} for m in exam.messages][-CHAT_HISTORY_LIMIT:]
    s.messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history
    return s


def chat_turn(db: DBSession, exam: Exam, message: str):
    with eng.LOCK:
        session = chat_session(db, exam)
        out = run_agent(session, message, eng.llm(), report=False)
        # classify_exam called from chat produces a new result: keep it so the UI reflects what the agent used
        return out
