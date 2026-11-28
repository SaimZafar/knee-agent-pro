import os, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_tmp = tempfile.mkdtemp(prefix="knee_test_")
os.environ.update(DATABASE_URL=f"sqlite:///{_tmp}/test.db", STORAGE_DIR=f"{_tmp}/storage", ARTIFACTS=f"{_tmp}/no_artifacts",
                  KB_DIR=str(ROOT / "kb"), SEED_DEMO="false", SECRET_KEY="test-secret")
os.environ.pop("LLM_API_KEY", None)
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))

import io
import numpy as np, pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def _auth(client, email, name="Tester"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "secret1"})
    assert r.status_code == 201, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def alice(client): return _auth(client, "alice@example.com", "Alice")


@pytest.fixture(scope="session")
def bob(client): return _auth(client, "bob@example.com", "Bob")


def npy_bytes(shape=(22, 64, 64), seed=0):
    buf = io.BytesIO(); np.save(buf, np.random.default_rng(seed).integers(0, 255, shape).astype(np.uint8)); return buf.getvalue()


@pytest.fixture
def make_exam(client, alice):
    def _make(title="Test exam", headers=None, **form):
        files = {p: (f"{p}.npy", npy_bytes(seed=i), "application/octet-stream") for i, p in enumerate(["sagittal", "coronal", "axial"])}
        return client.post("/api/exams", headers=headers or alice, data={"title": title, **form}, files=files)
    return _make


@pytest.fixture
def run_analysis(client, alice):
    def _run(exam_id, mode="fast", headers=None):
        r = client.post(f"/api/exams/{exam_id}/analyses", headers=headers or alice, json={"mode": mode})
        assert r.status_code == 202, r.text
        return client.get(f"/api/analyses/{r.json()['id']}", headers=headers or alice).json()   # background task has finished by now
    return _run
