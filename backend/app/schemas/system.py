from pydantic import BaseModel


class StatusOut(BaseModel):
    app: str
    version: str
    backend: str
    demo: bool
    folds: list[int]
    llm_configured: bool
    llm_model: str | None
    kb_notes: int
    database: str
    performance: dict


class KBDoc(BaseModel):
    id: str
    title: str
    source: str
    text: str
    score: float | None = None


class StatsOut(BaseModel):
    exams: int
    analyses: int
    sample_exams: int
    avg_latency_ms: float | None
    uncertain_results: int
    mean_probability: dict
    positive_rate_full_mode: dict
    recent: list
