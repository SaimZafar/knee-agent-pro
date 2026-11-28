"""Exam volumes on disk: storage/exams/<exam_id>/<plane>.npy (uint8, validated)."""
import shutil
from pathlib import Path
import numpy as np
from ..config import get_settings
from ..ml.common import PLANES


def exam_dir(exam_id: int) -> Path:
    return Path(get_settings().storage_dir) / "exams" / str(exam_id)


def save_exam(exam_id: int, vols: dict):
    d = exam_dir(exam_id); d.mkdir(parents=True, exist_ok=True)
    for p in PLANES:
        np.save(d / f"{p}.npy", vols[p])


def load_exam(exam_id: int) -> dict:
    d = exam_dir(exam_id)
    return {p: np.load(d / f"{p}.npy", allow_pickle=False) for p in PLANES}


def slice_of(exam_id: int, plane: str, index: int) -> np.ndarray:
    arr = np.load(exam_dir(exam_id) / f"{plane}.npy", mmap_mode="r", allow_pickle=False)
    if not 0 <= index < arr.shape[0]:
        raise IndexError(f"slice {index} out of range 0..{arr.shape[0] - 1}")
    return np.array(arr[index])


def delete_exam(exam_id: int):
    shutil.rmtree(exam_dir(exam_id), ignore_errors=True)
