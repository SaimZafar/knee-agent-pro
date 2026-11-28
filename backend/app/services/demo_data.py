"""Synthetic 'knee-like' volumes so the app can be demoed without the MRNet data. NOT real MRI."""
import numpy as np
from ..ml.common import PLANES


def _volume(rng, n=28, size=256):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32); c = size / 2
    vol = np.zeros((n, size, size), np.float32)
    shift = rng.uniform(-10, 10, 2)
    for s in range(n):
        t = s / (n - 1); env = np.sin(np.pi * (0.1 + 0.8 * t)) ** 0.5
        img = rng.normal(18, 6, (size, size))
        r = ((xx - c - shift[0]) / (92 * env + 8)) ** 2 + ((yy - c - shift[1]) / (104 * env + 8)) ** 2
        img += np.where(r < 1, 95 + 25 * np.cos(r * 5), 0)                           # soft tissue
        for dx in (-34, 34):                                                         # two bone-like structures
            rb = ((xx - c - dx - shift[0]) / (28 * env + 4)) ** 2 + ((yy - c - 6 - shift[1]) / (46 * env + 6)) ** 2
            img += np.where(rb < 1, 70 * (1 - rb) + 25, 0) - np.where(rb < 0.25, 40, 0)
        if rng.random() < 0.4:                                                        # a small bright blob
            bx, by = rng.uniform(80, 176, 2); img += 70 * np.exp(-(((xx - bx) ** 2 + (yy - by) ** 2) / (2 * (7 + 6 * env) ** 2)))
        vol[s] = img
    vol = (vol - vol.min()) / (vol.max() - vol.min() + 1e-6) * 255
    return vol.astype(np.uint8)


def synthetic_exam(seed: int | None = None) -> dict:
    rng = np.random.default_rng(seed)
    return {p: _volume(rng, n=int(rng.integers(24, 33))) for p in PLANES}
