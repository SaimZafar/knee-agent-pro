"""Writes sagittal.npy / coronal.npy / axial.npy of a synthetic exam (not real MRI) to test the upload form.
Usage (from backend/):  python scripts/make_sample_exam.py sample_exam 42"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.demo_data import synthetic_exam

out = Path(sys.argv[1] if len(sys.argv) > 1 else "sample_exam"); out.mkdir(parents=True, exist_ok=True)
for plane, vol in synthetic_exam(int(sys.argv[2]) if len(sys.argv) > 2 else 0).items():
    np.save(out / f"{plane}.npy", vol); print("wrote", out / f"{plane}.npy", vol.shape)
