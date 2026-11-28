"""Real backend: per-fold, per-plane ResNet18 checkpoints + logistic-regression stacker from the Colab notebook.
Ported unchanged in logic from the original project; plane_batch lives here so only this module needs PyTorch."""
import json, os, time
from pathlib import Path
import numpy as np, pandas as pd, torch, torch.nn.functional as F
from .common import PLANES, TASKS, MODES, pick_slices
from .backends import BaseBackend, finish, _sig
from .planenet import PlaneNet

MEAN = torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1)
STD = torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1)


def plane_batch(vol_u8, img, pos):
    """vol_u8: (S,H,W) uint8. Returns (tensor (1,n,3,img,img), slice indices used) for the K positions in `pos`."""
    idx = pick_slices(vol_u8.shape[0])[list(pos)]
    x = torch.from_numpy(vol_u8[idx]).float() / 255.0
    x = F.interpolate(x[:, None], size=(img, img), mode="bilinear", align_corners=False).repeat(1, 3, 1, 1)
    return ((x - MEAN) / STD).unsqueeze(0), idx


class CVEnsembleBackend(BaseBackend):
    name = "cv-ensemble"

    def __init__(self, folder="artifacts", folds=None, device=None):
        d = Path(folder); self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        if (d / "stack.json").exists():                              # preferred: no scikit-learn version dependence
            s = json.load(open(d / "stack.json"))
            coef = {t: np.array(s["coef"][t]) for t in TASKS}; icpt = {t: float(s["intercept"][t]) for t in TASKS}
        else:
            import joblib
            s = joblib.load(d / "stack.joblib")
            coef = {t: s["stackers"][t].coef_[0] for t in TASKS}; icpt = {t: float(s["stackers"][t].intercept_[0]) for t in TASKS}
        assert list(s["planes"]) == PLANES and list(s["tasks"]) == TASKS, "plane/task order differs from the app"
        self.pool, self.img, self.thr, self.coef, self.icpt = s["pool"], int(s["img"]), s["thr"], coef, icpt
        found = sorted(int(p.name.split("_")[0][1:]) for p in d.glob("f*_sagittal.pt"))
        want = folds if folds is not None else [int(x) for x in os.getenv("FOLDS_TO_USE", "0").split(",")]
        self.folds = [f for f in want if f in found and all((d / f"f{f}_{pl}.pt").exists() for pl in PLANES)]
        if not self.folds:
            raise FileNotFoundError(f"no complete fold (f<k>_sagittal/coronal/axial.pt) among {want} in {d}")
        self.models = {f: {pl: self._load(d / f"f{f}_{pl}.pt") for pl in PLANES} for f in self.folds}
        self.performance = self._performance(d)

    def _load(self, path):
        m = PlaneNet(self.pool); m.load_state_dict(torch.load(path, map_location="cpu")); return m.to(self.device).eval()

    @staticmethod
    def _performance(d):
        perf = {}
        try:
            n = pd.read_csv(d / "nested_oof_results.csv"); n = n[n.model.str.startswith("STACKER")]
            perf["nested_out_of_fold_n1130"] = {r.task: {"AUC": round(r.AUC, 3), "Accuracy": round(r.Accuracy, 3), "F1_macro": round(r["F1 macro"], 3)} for _, r in n.iterrows()}
        except Exception:
            pass
        try:
            e = pd.read_csv(d / "external_valid_results.csv")
            perf["official_valid_n120_previously_explored"] = {r.task: {"AUC": r.AUC, "Accuracy": r.Accuracy, "F1_macro": r["F1 macro"]} for _, r in e.iterrows()}
        except Exception:
            pass
        return perf

    @torch.inference_mode()
    def _plane(self, model, x):
        """x: (1,n,3,H,W). Returns plane logits (3,), per-slice contributions (3,n), bias (3,) with sum(contrib)+bias = logits."""
        n = x.shape[1]; f = model.enc(x.flatten(0, 1).to(self.device)).view(n, -1)            # (n,512)
        if model.pool == "max":
            W, b = model.head.weight, model.head.bias; z, arg = f.max(0)
            c = torch.zeros(3, n, device=f.device)
            for t in range(3):                                   # each feature is credited to the slice that gives its maximum
                c[t].index_add_(0, arg, W[t] * z)
        elif model.pool == "mean":
            W, b = model.head.weight, model.head.bias; c = (W @ f.T) / n
        else:
            att = torch.softmax(model.att(f), dim=0)             # (n,3)
            W = torch.cat([h.weight for h in model.heads]); b = torch.cat([h.bias for h in model.heads])
            c = ((W @ f.T) * att.T)
        return (c.sum(1) + b).cpu().numpy(), c.cpu().numpy(), b.cpu().numpy()

    @torch.inference_mode()
    def predict(self, vols, mode="fast"):
        if mode not in MODES:
            raise ValueError(f"mode must be one of {list(MODES)}")
        t0 = time.perf_counter(); arrs = self.validate(vols); pos = MODES[mode]
        xs = {pl: plane_batch(arrs[pl], self.img, pos) for pl in PLANES}
        logits, contribs, biases = [], [], []
        for f in self.folds:
            pl_logit, pl_contrib, pl_bias = {}, {}, {}
            for pl in PLANES:
                pl_logit[pl], pl_contrib[pl], pl_bias[pl] = self._plane(self.models[f][pl], xs[pl][0])
            z = np.zeros(3); c = {t: {} for t in TASKS}; bias = np.zeros(3)
            for i, t in enumerate(TASKS):
                w = self.coef[t]; bias[i] = self.icpt[t]; z[i] = self.icpt[t]
                for j, pl in enumerate(PLANES):
                    z[i] += w[j] * pl_logit[pl][i]; bias[i] += w[j] * pl_bias[pl][i]; c[t][pl] = w[j] * pl_contrib[pl][i]
            logits.append(z); contribs.append(c); biases.append(bias)
        logits = np.array(logits); mean_c = {t: {pl: np.mean([cb[t][pl] for cb in contribs], axis=0) for pl in PLANES} for t in TASKS}
        res = {"mode": mode, "slices_per_plane": len(pos), "n_folds_used": len(self.folds),
               "total_slices_in_exam": {p: int(arrs[p].shape[0]) for p in PLANES},
               "slices_used": {p: [int(i) for i in xs[p][1]] for p in PLANES},
               "contributions": {t: {pl: [round(float(v), 4) for v in mean_c[t][pl]] for pl in PLANES} for t in TASKS},
               "contribution_bias": {t: round(float(np.mean(biases, axis=0)[i]), 3) for i, t in enumerate(TASKS)}}
        res = finish(res, _sig(logits), logits, self.thr, self.name, False)
        res["latency_ms"] = round(1000 * (time.perf_counter() - t0), 1)
        return res
