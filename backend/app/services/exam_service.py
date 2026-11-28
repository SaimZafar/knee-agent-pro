import io
import numpy as np
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session as DBSession
from ..config import get_settings
from ..ml.common import PLANES, TASKS, validate_exam
from ..models import Analysis, Exam
from ..schemas import AnalysisSummary, ExamOut
from . import storage


def summarize(a: Analysis) -> AnalysisSummary:
    r = a.result or {}
    return AnalysisSummary(id=a.id, exam_id=a.exam_id, mode=a.mode, status=a.status, demo=a.demo, backend=a.backend,
                           probabilities=r.get("probabilities"), thresholds=r.get("thresholds"), calls=r.get("calls"),
                           calls_reliable=r.get("calls_reliable"), uncertain=r.get("uncertain"), latency_ms=a.latency_ms,
                           report_source=a.report_source, created_at=a.created_at)


def exam_out(exam: Exam) -> ExamOut:
    """Exam plus its most recent finished analysis (or the most recent one, if none has finished)."""
    done = next((a for a in exam.analyses if a.status == "done"), None)
    latest = done or (exam.analyses[0] if exam.analyses else None)
    out = ExamOut.model_validate(exam)
    out.latest, out.analysis_count = (summarize(latest) if latest else None), len(exam.analyses)
    return out


def parse_npy(upload: UploadFile, plane: str):
    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    data = upload.file.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise HTTPException(413, f"{plane}: file larger than {get_settings().max_upload_mb} MB")
    try:
        return np.load(io.BytesIO(data), allow_pickle=False)
    except Exception:
        raise HTTPException(422, f"{plane}: not a valid .npy file (pickled arrays are not accepted)")


IMAGE_EXTS = (".jpg", ".jpeg", ".png")


def parse_plane(files: list, plane: str):
    """One .npy volume, or one or more JPG/JPEG/PNG images stacked (sorted by file name) into a volume (slices, H, W)."""
    files = [f for f in files if f is not None and (f.filename or "")]
    if not files:
        raise HTTPException(422, f"{plane}: no file chosen")
    names = [(f.filename or "").lower() for f in files]
    if len(files) == 1 and names[0].endswith(".npy"):
        return parse_npy(files[0], plane)
    if not all(n.endswith(IMAGE_EXTS) for n in names):
        raise HTTPException(422, f"{plane}: upload one .npy file, or JPG/JPEG/PNG images (not a mix)")
    from PIL import Image, UnidentifiedImageError
    max_bytes = get_settings().max_upload_mb * 1024 * 1024
    ordered = sorted(files, key=lambda f: (f.filename or "").lower())
    slices, size, total = [], None, 0
    for f in ordered:
        data = f.file.read(max_bytes + 1)
        total += len(data)
        if total > max_bytes:
            raise HTTPException(413, f"{plane}: images larger than {get_settings().max_upload_mb} MB in total")
        try:
            img = Image.open(io.BytesIO(data)).convert("L")      # grayscale
        except (UnidentifiedImageError, OSError):
            raise HTTPException(422, f"{plane}: {f.filename} is not a valid image")
        size = size or img.size
        if img.size != size:
            img = img.resize(size)                                # match the first image
        slices.append(np.asarray(img, dtype=np.uint8))
    if len(slices) == 1:
        slices = slices * 2                                       # the pipeline needs at least 2 slices
    return np.stack(slices)


def create_exam(db: DBSession, owner_id: int, vols: dict, title: str, patient_ref="", notes="", source="upload", reference_labels=None) -> Exam:
    try:
        vols = validate_exam(vols)
    except ValueError as e:
        raise HTTPException(422, str(e))
    exam = Exam(owner_id=owner_id, title=title.strip() or "Untitled exam", patient_ref=patient_ref.strip(), notes=notes.strip(), source=source,
                n_slices={p: int(vols[p].shape[0]) for p in PLANES}, reference_labels=reference_labels)
    db.add(exam); db.commit(); db.refresh(exam)
    storage.save_exam(exam.id, vols)
    return exam


def parse_ref_labels(**flags) -> dict | None:
    out = {t: {"true": True, "false": False}[v.lower()] for t, v in flags.items() if v and v.lower() in ("true", "false")}
    return out or None
