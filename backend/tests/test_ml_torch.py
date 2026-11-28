"""Real-backend tests (decomposition is exact, helpers match the model). Skipped when PyTorch is not installed."""
import numpy as np, pytest
from pathlib import Path
from app.ml.common import PLANES, TASKS
from app.ml.backends import load_backend

torch = pytest.importorskip("torch")
from make_fake_artifacts import make                       # noqa: E402
from app.ml.cv_backend import CVEnsembleBackend, plane_batch   # noqa: E402


@pytest.fixture
def vols():
    rng = np.random.default_rng(1)
    return {p: rng.integers(0, 255, size=(int(rng.integers(20, 31)), 256, 256)).astype(np.uint8) for p in PLANES}


@pytest.fixture(scope="module", params=["max", "mean", "attn"])
def art(request, tmp_path_factory):
    return make(tmp_path_factory.mktemp(f"art_{request.param}"), pool=request.param, n_folds=2, img=64)


def test_decomposition_is_exact_for_every_pooling(art, vols):
    b = CVEnsembleBackend(art, folds=[0, 1], device="cpu")
    for mode in ("fast", "full"):
        r = b.predict(vols, mode)
        for t in TASKS:
            total = sum(sum(r["contributions"][t][p]) for p in PLANES) + r["contribution_bias"][t]
            assert abs(total - r["mean_logit"][t]) < 8e-3, (b.pool, mode, t)


def test_plane_helper_matches_model_forward(art, vols):
    b = CVEnsembleBackend(art, folds=[0], device="cpu")
    for pl in PLANES:
        x, _ = plane_batch(vols[pl], b.img, range(16)); m = b.models[0][pl]
        with torch.no_grad():
            direct = m(x).squeeze(0).numpy(); via, c, bias = b._plane(m, x)
        assert np.allclose(direct, via, atol=1e-4) and np.allclose(c.sum(1) + bias, via, atol=1e-4)


def test_load_backend_picks_real_with_artifacts(art):
    assert isinstance(load_backend(art), CVEnsembleBackend)


def test_missing_folds_raise(art):
    with pytest.raises(FileNotFoundError): CVEnsembleBackend(art, folds=[7], device="cpu")
