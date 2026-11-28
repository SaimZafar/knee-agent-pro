"""Writes artifacts in the same format as the Colab training notebook, with random weights. For tests and local development only."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.ml.common import PLANES, TASKS
from app.ml.planenet import PlaneNet


def make(folder, pool="max", n_folds=2, img=64, as_json=True, seed=0):
    d = Path(folder); d.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(seed); torch.manual_seed(seed)
    for f in range(n_folds):
        for pl in PLANES:
            torch.save(PlaneNet(pool).state_dict(), d / f"f{f}_{pl}.pt")
    coef = {t: rng.normal(0.8, 0.3, 3).tolist() for t in TASKS}; icpt = {t: float(rng.normal(0, 0.2)) for t in TASKS}
    thr = {t: float(rng.uniform(0.35, 0.65)) for t in TASKS}
    cfg = {"planes": PLANES, "tasks": TASKS, "pool": pool, "img": img, "k_slices": 16, "n_folds": n_folds, "thr": thr}
    if as_json:
        json.dump({**cfg, "coef": coef, "intercept": icpt}, open(d / "stack.json", "w"))
    else:
        import joblib
        from sklearn.linear_model import LogisticRegression
        st = {}
        for t in TASKS:
            lr = LogisticRegression(); lr.fit(rng.normal(size=(40, 3)), (rng.random(40) < .5).astype(int))
            lr.coef_, lr.intercept_ = np.array([coef[t]]), np.array([icpt[t]]); st[t] = lr
        joblib.dump({**cfg, "stackers": st}, d / "stack.joblib")
    (d / "nested_oof_results.csv").write_text("model,task,AUC,Accuracy,F1 macro\n" + "\n".join(f"STACKER (3 planes),{t},0.9,0.85,0.8" for t in TASKS) + "\n")
    (d / "external_valid_results.csv").write_text("task,AUC,Accuracy,F1 macro\n" + "\n".join(f"{t},0.912 [0.85-0.96],0.8 [0.7-0.9],0.78 [0.6-0.9]" for t in TASKS) + "\n")
    return d


if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "artifacts")
