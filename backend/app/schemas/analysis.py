import datetime as dt
from typing import Literal
from pydantic import BaseModel, ConfigDict


class AnalysisCreate(BaseModel):
    mode: Literal["fast", "full"] = "fast"


class AnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    exam_id: int
    mode: str
    status: str
    error: str | None = None
    result: dict | None = None
    report_text: str = ""
    report_source: str = ""
    trace: list = []
    rejected_numbers: list = []
    backend: str = ""
    demo: bool = False
    latency_ms: float | None = None
    created_at: dt.datetime
    finished_at: dt.datetime | None = None
