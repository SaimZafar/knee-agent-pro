import json
import pytest
from conftest import npy_bytes
from app.ml.common import PLANES, TASKS
from app.ml.llm import Msg, ToolCall
from app.services import engine as eng


def test_auth_flow(client):
    assert client.get("/api/exams").status_code == 401
    r = client.post("/api/auth/register", json={"name": "Zed", "email": "Zed@Example.com", "password": "secret1"}); assert r.status_code == 201
    assert client.post("/api/auth/register", json={"name": "Zed", "email": "zed@example.com", "password": "secret1"}).status_code == 409
    assert client.post("/api/auth/register", json={"name": "Z", "email": "not-an-email", "password": "secret1"}).status_code == 422
    assert client.post("/api/auth/login", json={"email": "zed@example.com", "password": "wrong"}).status_code == 401
    ok = client.post("/api/auth/login", json={"email": "ZED@example.com", "password": "secret1"}).json()
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {ok['access_token']}"}).json()
    assert me["email"] == "zed@example.com" and "password" not in json.dumps(me)
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer garbage"}).status_code == 401


def test_status_is_public_and_reports_demo(client):
    s = client.get("/api/system/status").json()
    assert s["demo"] is True and s["backend"] == "demo" and s["llm_configured"] is False and s["kb_notes"] == 3


def test_upload_validation_and_listing(client, alice, make_exam):
    r = make_exam("Knee A", patient_ref="P-001", ref_acl="true", ref_meniscus="false"); assert r.status_code == 201, r.text
    e = r.json(); assert e["n_slices"] == {p: 22 for p in PLANES} and e["reference_labels"] == {"acl": True, "meniscus": False} and e["latest"] is None
    bad = client.post("/api/exams", headers=alice, data={"title": "bad"}, files={p: (f"{p}.npy", b"not numpy", "application/octet-stream") for p in PLANES})
    assert bad.status_code == 422
    flat = {p: (f"{p}.npy", npy_bytes((5, 5)), "application/octet-stream") for p in PLANES}
    assert client.post("/api/exams", headers=alice, data={"title": "flat"}, files=flat).status_code == 422
    assert client.post("/api/exams", headers=alice, data={"title": "missing"}, files={"sagittal": ("s.npy", npy_bytes(), "x")}).status_code == 422
    assert any(x["id"] == e["id"] for x in client.get("/api/exams?q=P-001", headers=alice).json())
    assert client.get("/api/exams?q=zzzz-nothing", headers=alice).json() == []
    u = client.patch(f"/api/exams/{e['id']}", headers=alice, json={"title": "Knee A (renamed)", "notes": "n"}).json()
    assert u["title"] == "Knee A (renamed)" and u["notes"] == "n"


def test_exams_are_private_to_their_owner(client, alice, bob, make_exam):
    eid = make_exam("Alice only").json()["id"]
    for path in (f"/api/exams/{eid}", f"/api/exams/{eid}/slices/axial/0", f"/api/exams/{eid}/analyses", f"/api/exams/{eid}/chat"):
        assert client.get(path, headers=bob).status_code == 404, path
    assert client.delete(f"/api/exams/{eid}", headers=bob).status_code == 404
    assert client.post(f"/api/exams/{eid}/analyses", headers=bob, json={"mode": "fast"}).status_code == 404
    assert all(x["id"] != eid for x in client.get("/api/exams", headers=bob).json())


def test_slice_images(client, alice, make_exam):
    eid = make_exam().json()["id"]
    r = client.get(f"/api/exams/{eid}/slices/axial/3", headers=alice)
    assert r.status_code == 200 and r.headers["content-type"] == "image/png" and r.content[:4] == b"\x89PNG"
    assert client.get(f"/api/exams/{eid}/slices/axial/3?size=64", headers=alice).status_code == 200
    assert client.get(f"/api/exams/{eid}/slices/axial/999", headers=alice).status_code == 404
    assert client.get(f"/api/exams/{eid}/slices/oblique/0", headers=alice).status_code == 404


def test_sample_exam_and_delete_removes_files(client, alice):
    e = client.post("/api/exams/sample", headers=alice, json={"seed": 3}).json()
    assert e["source"] == "sample" and all(24 <= n <= 32 for n in e["n_slices"].values())
    from app.services import storage
    assert storage.exam_dir(e["id"]).exists()
    assert client.delete(f"/api/exams/{e['id']}", headers=alice).status_code == 204
    assert not storage.exam_dir(e["id"]).exists() and client.get(f"/api/exams/{e['id']}", headers=alice).status_code == 404


def test_analysis_lifecycle_report_and_exports(client, alice, make_exam, run_analysis):
    eid = make_exam().json()["id"]
    a = run_analysis(eid, "full")
    assert a["status"] == "done" and a["demo"] and a["mode"] == "full" and a["report_source"] == "template" and "DEMO MODE" in a["report_text"]
    r = a["result"]; assert set(r["probabilities"]) == set(TASKS) and r["calls_reliable"] and len(r["slices_used"]["axial"]) == 16
    run_analysis(eid, "fast")
    assert [x["mode"] for x in client.get(f"/api/exams/{eid}/analyses", headers=alice).json()] == ["fast", "full"]
    exam = client.get(f"/api/exams/{eid}", headers=alice).json(); assert exam["analysis_count"] == 2 and exam["latest"]["mode"] == "fast"
    pdf = client.get(f"/api/analyses/{a['id']}/report.pdf", headers=alice); assert pdf.status_code == 200 and pdf.content[:5] == b"%PDF-"
    md = client.get(f"/api/analyses/{a['id']}/report.md", headers=alice); assert md.status_code == 200 and "radiologist" in md.text
    assert client.delete(f"/api/analyses/{a['id']}", headers=alice).status_code == 204
    assert client.get(f"/api/analyses/{a['id']}", headers=alice).status_code == 404


def test_analysis_rejects_unknown_mode(client, alice, make_exam):
    eid = make_exam().json()["id"]
    assert client.post(f"/api/exams/{eid}/analyses", headers=alice, json={"mode": "turbo"}).status_code == 422


def test_failed_analysis_is_reported_not_stuck(client, alice, make_exam, run_analysis):
    from app.services import storage
    import shutil
    eid = make_exam().json()["id"]; shutil.rmtree(storage.exam_dir(eid))
    a = run_analysis(eid); assert a["status"] == "failed" and a["error"]
    assert client.get(f"/api/analyses/{a['id']}/report.pdf", headers=alice).status_code == 409


def test_chat_without_llm_uses_stored_results_and_persists(client, alice, make_exam, run_analysis):
    eid = make_exam().json()["id"]
    first = client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": "what are the probabilities?"}).json()
    assert "analysis" in first["assistant"]["content"].lower()
    run_analysis(eid, "full")
    ev = client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": "Which slices drove the ACL score?"}).json()
    assert ev["assistant"]["source"] == "rules" and "ACL tear" in ev["assistant"]["content"] and "slice" in ev["assistant"]["content"]
    un = client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": "how uncertain is the meniscus result?"}).json()
    assert "fold spread" in un["assistant"]["content"] and "meniscal tear" in un["assistant"]["content"]
    lim = client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": "can I use this to diagnose?"}).json()
    assert "[kb:" in lim["assistant"]["content"]
    assert len(client.get(f"/api/exams/{eid}/chat", headers=alice).json()) == 8
    assert client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": ""}).status_code == 422
    assert client.delete(f"/api/exams/{eid}/chat", headers=alice).status_code == 204
    assert client.get(f"/api/exams/{eid}/chat", headers=alice).json() == []


class ScriptedLLM:
    """Calls the three tools, then writes a report from tool output (or deliberately invents a number)."""
    def __init__(self, lie=False): self.lie, self.n = lie, 0
    def chat(self, messages, tools):
        self.n += 1
        steps = [("classify_exam", {"mode": "fast"}), ("explain_evidence", {"task": "acl"}), ("search_guidelines", {"query": "slice contribution"})]
        if self.n <= len(steps):
            return Msg(None, [ToolCall(f"c{self.n}", steps[self.n - 1][0], json.dumps(steps[self.n - 1][1]))])
        res = next(json.loads(m["content"]) for m in messages if m["role"] == "tool" and "probabilities" in m["content"])
        p = 0.99 if self.lie else res["probabilities"]["acl"]
        return Msg(f"ACL probability {p:.2f} in {res['mode']} mode. Not a diagnosis; a radiologist must review.")


@pytest.mark.parametrize("lie", [False, True])
def test_llm_report_is_grounded_or_replaced(client, alice, make_exam, run_analysis, monkeypatch, lie):
    monkeypatch.setitem(eng.init(), "llm", ScriptedLLM(lie=lie))
    a = run_analysis(make_exam().json()["id"], "fast")
    if lie:
        assert a["report_source"] == "template" and a["rejected_numbers"] == ["0.99"]
    else:
        assert a["report_source"] == "llm" and [t["tool"] for t in a["trace"]] == ["classify_exam", "explain_evidence", "search_guidelines"]


def test_llm_chat_marks_source(client, alice, make_exam, run_analysis, monkeypatch):
    eid = make_exam().json()["id"]; run_analysis(eid, "fast")
    monkeypatch.setitem(eng.init(), "llm", ScriptedLLM())
    r = client.post(f"/api/exams/{eid}/chat", headers=alice, json={"message": "summarise"}).json()
    assert r["assistant"]["source"] == "llm" and len(r["trace"]) == 3


def test_stats_and_kb(client, alice, make_exam, run_analysis):
    run_analysis(make_exam().json()["id"], "full")
    s = client.get("/api/stats", headers=alice).json()
    assert s["exams"] >= 1 and s["analyses"] >= 1 and set(s["mean_probability"]) == set(TASKS) and s["recent"] and s["recent"][0]["exam_title"]
    assert len(client.get("/api/kb", headers=alice).json()) == 3
    hit = client.get("/api/kb/search?q=slice contribution maps", headers=alice).json()
    assert hit and hit[0]["id"] == "reading_contribution_maps"
    assert client.get("/api/kb/search?q=x").status_code == 401
