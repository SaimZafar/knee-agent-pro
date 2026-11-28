import datetime as dt
from pydantic import BaseModel, ConfigDict


class AnalysisSummary(BaseModel):
    """Light view of an analysis for lists (no per-slice contributions)."""
    id: int
    exam_id: int
    mode: str
    status: str
    demo: bool
    backend: str
    probabilities: dict | None = None
    thresholds: dict | None = None
    calls: dict | None = None
    calls_reliable: bool | None = None
    uncertain: dict | None = None
    latency_ms: float | None = None
    report_source: str = ""
    created_at: dt.datetime


class ExamOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    patient_ref: str
    notes: str
    source: str
    n_slices: dict
    reference_labels: dict | None = None
    created_at: dt.datetime
    latest: AnalysisSummary | None = None
    analysis_count: int = 0


class SampleIn(BaseModel):
    title: str = "Synthetic sample exam"
    seed: int | None = None


class ExamUpdate(BaseModel):
    title: str | None = None
    patient_ref: str | None = None
    notes: str | None = None
