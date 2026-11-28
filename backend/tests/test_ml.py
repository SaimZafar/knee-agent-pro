import json, sys
from pathlib import Path
import numpy as np, pytest
from app.ml.common import PLANES, TASKS, validate_exam
from app.ml.backends import DemoBackend, load_backend
from app.ml.kb import KB
from app.ml.agent import Session, answer_from_results, run_agent, template_report, ungrounded_numbers

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def vols():
    rng = np.random.default_rng(1)
    return {p: rng.integers(0, 255, size=(int(rng.integers(20, 31)), 256, 256)).astype(np.uint8) for p in PLANES}


def test_demo_backend_is_flagged_deterministic_and_consistent(vols):
    d = DemoBackend(); a, b = d.predict(vols, "full"), d.predict(vols, "full")
    assert a["demo"] and a["probabilities"] == b["probabilities"]
    for t in TASKS:
        assert abs(sum(sum(a["contributions"][t][p]) for p in PLANES) + a["contribution_bias"][t] - a["mean_logit"][t]) < 8e-3
    assert "DEMO MODE" in template_report(a)


def test_validate_and_bad_input(vols):
    with pytest.raises(ValueError): DemoBackend().predict({"sagittal": vols["sagittal"]}, "fast")
    with pytest.raises(ValueError): DemoBackend().predict({**vols, "axial": np.zeros((5, 5))}, "fast")
    with pytest.raises(ValueError): DemoBackend().predict(vols, "turbo")
    f = validate_exam({p: np.random.rand(4, 8, 8) * 1000 for p in PLANES}); assert all(a.dtype == np.uint8 for a in f.values())


def test_load_backend_without_artifacts_is_demo(tmp_path):
    assert isinstance(load_backend(tmp_path), DemoBackend)


def test_grounding_check():
    out = {"probabilities": {"acl": 0.837}, "perf": {"AUC": "0.912 [0.85-0.96]"}}
    assert ungrounded_numbers("ACL probability 0.84 (84%), AUC 0.91 with 0.85 to 0.96 from 8 slices [kb:a1]", [out]) == []
    assert ungrounded_numbers("ACL probability 0.91", [{"probabilities": {"acl": 0.837}}]) == ["0.91"]
    assert ungrounded_numbers("risk is 40%", [out]) == ["40%"]


def test_kb_search():
    r = KB(ROOT / "kb").search("which slices contributed to the score", 2)
    assert r and r[0]["id"] == "reading_contribution_maps"


def test_rule_based_answers_use_only_engine_numbers(vols):
    s = Session(DemoBackend(), KB(ROOT / "kb"), vols=vols); s.last_mode = "full"
    assert "first" in answer_from_results(s, "anything").lower()
    out = run_agent(s, "analyse", None); assert out.source == "template" and "full mode" in out.text
    r = s.results["full"]
    txt = answer_from_results(s, "what is the acl probability?")
    assert f"{r['probabilities']['acl']:.3f}" in txt and "DEMO MODE" in txt
    assert "slice" in answer_from_results(s, "which slices drove the meniscus score?")
    assert "[kb:" in answer_from_results(s, "what are the limits?")
    assert "Try:" in answer_from_results(s, "banana")
