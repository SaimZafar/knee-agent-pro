from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_user, owned_exam
from ..models import Analysis, Exam, User
from ..schemas import AnalysisCreate, AnalysisOut, AnalysisSummary
from ..services.analysis_service import run_analysis
from ..services.exam_service import summarize
from ..services.report_pdf import build_pdf

router = APIRouter(prefix="/api", tags=["analyses"])


def owned_analysis(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)) -> Analysis:
    a = db.get(Analysis, analysis_id)
    if not a or a.exam.owner_id != user.id:
        raise HTTPException(404, "Analysis not found")
    return a


@router.post("/exams/{exam_id}/analyses", response_model=AnalysisOut, status_code=202)
def start_analysis(body: AnalysisCreate, bg: BackgroundTasks, exam: Exam = Depends(owned_exam), db: Session = Depends(get_db)):
    """Queues an analysis and returns immediately; poll GET /api/analyses/{id} until status is done or failed."""
    a = Analysis(exam_id=exam.id, mode=body.mode, status="queued")
    db.add(a); db.commit(); db.refresh(a)
    bg.add_task(run_analysis, a.id)
    return a


@router.get("/exams/{exam_id}/analyses", response_model=list[AnalysisSummary])
def list_analyses(exam: Exam = Depends(owned_exam)):
    return [summarize(a) for a in exam.analyses]


@router.get("/analyses/{analysis_id}", response_model=AnalysisOut)
def get_analysis(a: Analysis = Depends(owned_analysis)):
    return a


@router.delete("/analyses/{analysis_id}", status_code=204)
def delete_analysis(a: Analysis = Depends(owned_analysis), db: Session = Depends(get_db)):
    db.delete(a); db.commit()
    return Response(status_code=204)


def _done(a: Analysis):
    if a.status != "done" or not a.result:
        raise HTTPException(409, "Analysis has not finished")


@router.get("/analyses/{analysis_id}/report.pdf")
def report_pdf(a: Analysis = Depends(owned_analysis)):
    _done(a)
    return Response(build_pdf(a.exam, a), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="knee-report-exam{a.exam_id}-analysis{a.id}.pdf"'})


@router.get("/analyses/{analysis_id}/report.md")
def report_md(a: Analysis = Depends(owned_analysis)):
    _done(a)
    return Response(a.report_text, media_type="text/markdown",
                    headers={"Content-Disposition": f'attachment; filename="knee-report-exam{a.exam_id}-analysis{a.id}.md"'})
