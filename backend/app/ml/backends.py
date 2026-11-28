"""Inference backends with one interface: predict(vols, mode) -> result dict.
 - CVEnsembleBackend (cv_backend.py): the Colab artifacts (per-fold, per-plane PlaneNet checkpoints + stacker). Needs PyTorch.
 - DemoBackend: clearly-labelled placeholder numbers so the whole app works before the models exist. Needs only NumPy.
Use load_backend() to pick automatically."""
import hashlib, os, time
from pathlib import Path
import numpy as np
from .common import PLANES, TASKS, MODES, pick_slices, validate_exam

UNCERTAIN_BAND = 0.10        # heuristic: calibrated probability within +/-0.10 of the task threshold is flagged uncertain
FOLD_SPREAD_FLAG = 0.25      # heuristic: folds disagree by more than this
_sig = lambda z: 1 / (1 + np.exp(-z))


class BaseBackend:
    name, demo, performance = "base", False, {}
    folds: list = []
    validate = staticmethod(validate_exam)

    @staticmethod
    def top_evidence(result, task, k=3):
        """Largest positive slice contributions per plane for one task (logit units of the stacked score)."""
        out = {}
        for p in PLANES:
            c = np.array(result["contributions"][task][p]); order = np.argsort(-c)[:k]
            out[p] = [{"slice_index": result["slices_used"][p][int(i)], "of_total": result["total_slices_in_exam"][p],
                       "contribution": round(float(c[int(i)]), 3)} for i in order]
        return out


def finish(result, probs_by_fold, logits_by_fold, thr, backend, demo):
    probs = np.mean(probs_by_fold, axis=0); spread = probs_by_fold.max(0) - probs_by_fold.min(0)
    result.update({
        "backend": backend, "demo": demo, "probabilities": {t: round(float(probs[i]), 3) for i, t in enumerate(TASKS)},
        "thresholds": {t: round(float(thr[t]), 3) for t in TASKS},
        "calls": {t: bool(probs[i] >= thr[t]) for i, t in enumerate(TASKS)},
        "calls_reliable": result["mode"] == "full",          # thresholds were tuned on full-mode predictions
        "uncertain": {t: bool(abs(probs[i] - thr[t]) < UNCERTAIN_BAND or spread[i] > FOLD_SPREAD_FLAG) for i, t in enumerate(TASKS)},
        "fold_probabilities": {t: [round(float(x), 3) for x in probs_by_fold[:, i]] for i, t in enumerate(TASKS)},
        "fold_spread": {t: round(float(spread[i]), 3) for i, t in enumerate(TASKS)},
        "mean_logit": {t: round(float(np.mean(logits_by_fold, axis=0)[i]), 3) for i, t in enumerate(TASKS)}})
    return result


class DemoBackend(BaseBackend):
    """Placeholder numbers derived from a hash of the upload. They are NOT model outputs."""
    name, demo, performance = "demo", True, {}
    folds = [0]

    def predict(self, vols, mode="fast"):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {list(MODES)}")
        t0 = time.perf_counter(); arrs = self.validate(vols); pos = MODES[mode]
        seed = int(hashlib.sha256(b"".join(arrs[p][:: max(1, len(arrs[p]) // 4)].tobytes()[:4096] for p in PLANES)).hexdigest()[:8], 16)
        rng = np.random.default_rng(seed); n = len(pos)
        c = {t: {p: rng.normal(0, 0.25, n) for p in PLANES} for t in TASKS}; bias = rng.normal(0, 0.5, 3)
        z = np.array([sum(c[t][p].sum() for p in PLANES) + bias[i] for i, t in enumerate(TASKS)])
        res = {"mode": mode, "slices_per_plane": n, "n_folds_used": 1,
               "total_slices_in_exam": {p: int(arrs[p].shape[0]) for p in PLANES},
               "slices_used": {p: [int(i) for i in pick_slices(arrs[p].shape[0])[list(pos)]] for p in PLANES},
               "contributions": {t: {p: [round(float(v), 4) for v in c[t][p]] for p in PLANES} for t in TASKS},
               "contribution_bias": {t: round(float(bias[i]), 3) for i, t in enumerate(TASKS)}}
        res = finish(res, _sig(z)[None, :], z[None, :], {t: 0.5 for t in TASKS}, self.name, True)
        res["latency_ms"] = round(1000 * (time.perf_counter() - t0), 1)
        return res


def load_backend(folder=None):
    folder = Path(folder or os.getenv("ARTIFACTS", "artifacts"))
    if (folder / "stack.json").exists() or (folder / "stack.joblib").exists():
        from .cv_backend import CVEnsembleBackend          # imports torch only when real artifacts exist
        return CVEnsembleBackend(folder)
    print(f"[knee] no stacker found in {folder}: starting in DEMO mode (placeholder numbers)")
    return DemoBackend()
