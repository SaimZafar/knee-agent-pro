from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import current_user, owned_exam
from ..ml.common import PLANES
from ..models import Exam, User
from ..schemas import ExamOut, ExamUpdate, SampleIn
from ..services import storage
from ..services.demo_data import synthetic_exam
from ..services.exam_service import create_exam, exam_out, parse_plane, parse_ref_labels
from ..services.images import png_bytes

router = APIRouter(prefix="/api/exams", tags=["exams"])


@router.get("", response_model=list[ExamOut])
def list_exams(q: str = Query("", max_length=100), limit: int = Query(100, ge=1, le=500), user: User = Depends(current_user), db: Session = Depends(get_db)):
    stmt = select(Exam).where(Exam.owner_id == user.id)
    if q.strip():
        like = f"%{q.strip()}%"; stmt = stmt.where(or_(Exam.title.ilike(like), Exam.patient_ref.ilike(like), Exam.notes.ilike(like)))
    return [exam_out(e) for e in db.scalars(stmt.order_by(Exam.id.desc()).limit(limit))]


@router.post("", response_model=ExamOut, status_code=201)
def upload_exam(title: str = Form(...), patient_ref: str = Form(""), notes: str = Form(""),
                ref_abnormal: str = Form(""), ref_acl: str = Form(""), ref_meniscus: str = Form(""),
                sagittal: list[UploadFile] = File(...), coronal: list[UploadFile] = File(...), axial: list[UploadFile] = File(...),
                user: User = Depends(current_user), db: Session = Depends(get_db)):
    vols = {p: parse_plane(f, p) for p, f in zip(PLANES, (sagittal, coronal, axial))}
    labels = parse_ref_labels(abnormal=ref_abnormal, acl=ref_acl, meniscus=ref_meniscus)
    return exam_out(create_exam(db, user.id, vols, title, patient_ref, notes, "upload", labels))


@router.post("/sample", response_model=ExamOut, status_code=201)
def sample_exam(body: SampleIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Create an exam from synthetic volumes (clearly marked as not real MRI) so the app can be demoed without data."""
    return exam_out(create_exam(db, user.id, synthetic_exam(body.seed), body.title, "SYNTHETIC", "Synthetic volumes for demonstration. Not a real MRI.", "sample"))


@router.get("/{exam_id}", response_model=ExamOut)
def get_exam(exam: Exam = Depends(owned_exam)):
    return exam_out(exam)


@router.patch("/{exam_id}", response_model=ExamOut)
def update_exam(body: ExamUpdate, exam: Exam = Depends(owned_exam), db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_none=True).items():
        setattr(exam, k, v.strip() if k != "notes" else v)
    if not exam.title:
        raise HTTPException(422, "Title cannot be empty")
    db.commit()
    return exam_out(exam)


@router.delete("/{exam_id}", status_code=204)
def delete_exam(exam: Exam = Depends(owned_exam), db: Session = Depends(get_db)):
    storage.delete_exam(exam.id); db.delete(exam); db.commit()
    return Response(status_code=204)


@router.get("/{exam_id}/slices/{plane}/{index}")
def get_slice(plane: str, index: int, size: int | None = Query(None, ge=32, le=1024), exam: Exam = Depends(owned_exam)):
    if plane not in PLANES:
        raise HTTPException(404, f"plane must be one of {PLANES}")
    try:
        arr = storage.slice_of(exam.id, plane, index)
    except IndexError as e:
        raise HTTPException(404, str(e))
    except FileNotFoundError:
        raise HTTPException(404, "Exam volumes are missing on disk")
    return Response(png_bytes(arr, size), media_type="image/png", headers={"Cache-Control": "private, max-age=3600"})
