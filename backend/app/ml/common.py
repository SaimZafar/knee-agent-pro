"""Shared constants and numpy-only helpers (no torch import, so demo mode runs without PyTorch).
Mirrors the Colab training notebook: K_SLICES=16, evenly spaced slices."""
import math
import numpy as np

PLANES = ["sagittal", "coronal", "axial"]
TASKS = ["abnormal", "acl", "meniscus"]
K = 16                                                              # slices sampled per plane
FULL_POS = list(range(K))
FAST_POS = [int(math.floor((i + 0.5) * K / 8)) for i in range(8)]   # 1,3,...,15: an evenly spread half
MODES = {"full": FULL_POS, "fast": FAST_POS}


def pick_slices(n_slices, k=K):
    """k evenly spaced slice indices (the evaluation-time rule of the training notebook)."""
    return np.round(np.linspace(0, n_slices - 1, k)).astype(int)


def validate_exam(vols):
    """vols: {plane: array (S,H,W)} -> uint8 arrays; raises ValueError on bad input."""
    missing = [p for p in PLANES if p not in vols]
    if missing:
        raise ValueError(f"missing planes: {missing}")
    out = {}
    for p in PLANES:
        a = np.asarray(vols[p])
        if a.ndim != 3 or a.shape[0] < 2:
            raise ValueError(f"{p}: expected an array of shape (slices, H, W) with at least 2 slices, got {a.shape}")
        if a.dtype != np.uint8:
            a = a.astype(np.float32); lo, hi = float(a.min()), float(a.max())
            a = np.clip((a - lo) / (hi - lo + 1e-6) * 255, 0, 255).astype(np.uint8)
        out[p] = a
    return out
