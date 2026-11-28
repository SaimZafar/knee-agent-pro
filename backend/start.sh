#!/bin/sh
python - <<'PY'
import os, sys, urllib.request
from pathlib import Path
base = os.getenv("MODEL_BASE_URL", "").rstrip("/")
art = Path(os.getenv("ARTIFACTS", "artifacts")); art.mkdir(exist_ok=True)
files = ["stack.json"] + [f"f{k}_{pl}.pt" for k in os.getenv("FOLDS_TO_USE", "0").split(",") for pl in ("sagittal", "coronal", "axial")]
for name in files:
    dest = art / name
    if dest.exists() and dest.stat().st_size > 0:
        continue
    if not base:
        print(f"[start] {name} missing and MODEL_BASE_URL not set", file=sys.stderr); continue
    print(f"[start] downloading {name}", flush=True)
    urllib.request.urlretrieve(f"{base}/{name}", dest)
PY
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"