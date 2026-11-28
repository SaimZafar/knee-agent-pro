# Knee MRI Evidence Agent (MRNet research prototype), web app
 
> **Research prototype. Not a medical device. Not for diagnosis or treatment decisions.** A qualified radiologist must review any real exam.
 
Upload a knee MRI exam (three MRNet `.npy` volumes: sagittal, coronal, axial). The app returns probabilities for **abnormal / ACL tear / meniscal tear**, shows **which slices contributed most** to each score, writes an agent report, keeps a per-exam chat, and exports a PDF. Everything is stored per user in a SQL database.
 
The ML pipeline (ResNet18 per plane, logistic stacker, exact per-slice contributions, number-grounding check) lives in `backend/app/ml/`. The LLM agent is optional: without a key the app still gives real model predictions, evidence slices, a template report and rule-based chat.
 
## Stack
| Layer | Tech |
|---|---|
| API | FastAPI, Pydantic v2, JWT auth (PyJWT + bcrypt) |
| Database | SQLAlchemy 2.0 ORM. SQLite by default, PostgreSQL by changing `DATABASE_URL` |
| Frontend | React 18 + TypeScript + Vite + React Router (no UI library, plain CSS in `src/styles.css`) |
| ML | PyTorch (only when real models are present), NumPy; LLM via any OpenAI-compatible API (optional) |
 
## MVC layout
```
backend/app/
  models/        M  SQLAlchemy tables: User, Exam, Analysis, ChatMessage
  schemas/       V  Pydantic response/request shapes (what the API returns)
  controllers/   C  FastAPI routers: auth, exams, analyses, chat, system
  services/         business logic: storage, analysis runner, PDF, seed, synthetic data
  ml/               model code: backends, agent, kb, llm (torch is imported lazily)
frontend/src/
  models/        M  TypeScript types mirroring the API
  controllers/   C  api.ts (all HTTP), auth.tsx (session), hooks.ts (loading, polling)
  views/         V  pages/ and components/ (React)
```
 
## Run it (about two minutes)
```bash
# 1. backend  (Python 3.11+)
cd backend
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                      # optional
uvicorn app.main:app --reload                             # http://localhost:8000  (API docs: /docs)
 
# 2. frontend, development mode with hot reload (second terminal)
cd frontend
npm install
npm run dev                                               # http://localhost:5173, proxies /api to :8000
```
Open the app and click **Fill in the demo account** (`demo@knee.ai` / `demo1234`). A synthetic exam with two analyses is created on first start.
 
**One-process mode:** `cd frontend && npm install && npm run build`, then run only the backend. FastAPI serves `frontend/dist` on :8000. A pre-built `dist/` is included in this zip, so starting just the backend already serves the full app.
**Docker:** `docker compose up --build` (app + PostgreSQL) on :8000.
 
Always start `uvicorn` from the `backend/` folder (paths like `artifacts`, `kb`, `storage` are relative to it).
 
## What works
- Register / sign in (JWT); every exam, analysis and chat is private to its owner
- Upload three `.npy` volumes (validated, 200 MB limit each, pickles refused) with title, anonymised patient reference, notes and optional reference labels; or create a **synthetic sample exam** with one click (clearly labelled, not real MRI)
- Slice viewer for all three planes with a slider; dots mark the slices the model sampled and the sign of their contribution
- Analyses run in the background (fast = 8 slices/plane, full = 16), status polled live, full history per exam
- Probability cards with tuned threshold, call (full mode only), uncertainty flag, per-fold dots, comparison with your reference labels
- Evidence panel per label: top slices per plane and a bar chart of every slice's contribution; click to jump in the viewer
- Agent report (LLM with numbers verified against tool output, otherwise a deterministic template) and agent trace
- Chat per exam, persisted. With an LLM the agent calls its tools; **without one, answers are built from the stored results** (evidence, uncertainty, probabilities, limits)
- PDF report (results, top slices, report text) and Markdown download
- Dashboard stats, searchable exam list, knowledge-base browser and search, edit / delete exam
## Plugging in the trained models (from the Colab notebook)
Copy into `backend/artifacts/`: `f0_sagittal.pt`, `f0_coronal.pt`, `f0_axial.pt` (more folds optional), `stack.json`, optionally `nested_oof_results.csv` and `external_valid_results.csv`. Then `pip install -r requirements-ml.txt` and restart. The header pill switches from "DEMO models" to the real backend. `stack.json` is created at the end of the notebook:
```python
json.dump({"planes": PLANES, "tasks": TASKS, "pool": POOL, "img": IMG, "k_slices": K_SLICES, "thr": thr,
           "coef": {t: stackers[t].coef_[0].tolist() for t in TASKS},
           "intercept": {t: float(stackers[t].intercept_[0]) for t in TASKS}}, open(f"{OUT_DIR}/stack.json", "w"))
```
Without artifacts the app runs in **DEMO mode**: placeholder numbers derived from a hash of the upload, labelled as such in the header, dashboard, report and PDF.
 
## Optional LLM agent
The LLM is optional. Set `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` in `backend/.env` (Groq, OpenRouter, OpenAI, a local server...), then restart; the header shows `LLM on`. The model must support tool calling. If the provider errors or rate-limits, the app falls back to the template report. Example (OpenRouter): `LLM_BASE_URL=https://openrouter.ai/api/v1`, `LLM_MODEL=google/gemma-4-31b-it:free`. Tools: `classify_exam`, `explain_evidence`, `search_guidelines`. Every percentage or decimal in the LLM's text must match a number returned by a tool, otherwise the text is replaced by the template report and the rejected numbers are shown.
 
## Configuration
`DATABASE_URL`, `SECRET_KEY`, `SEED_DEMO`, `CORS_ORIGINS`, `MAX_UPLOAD_MB`, `ARTIFACTS`, `FOLDS_TO_USE`, `KB_DIR`, `STORAGE_DIR`, `STATIC_DIR`, `LLM_*`. See `backend/.env.example`. Exam volumes are stored under `STORAGE_DIR/exams/<id>/`. To test the upload form without data: `python scripts/make_sample_exam.py sample_exam 42` writes three synthetic `.npy` files.
 
## Tests
```bash
cd backend && pip install -r requirements-dev.txt && python -m pytest -q tests
```
API tests cover auth, ownership isolation, upload validation, slice images, analysis lifecycle, failure handling, PDF/Markdown export, chat with and without an LLM (scripted, including a made-up number being rejected), stats and the knowledge base. `tests/test_ml_torch.py` (the contribution decomposition is exact for max/mean/attention pooling) needs PyTorch and is skipped without it.
 
## Hackathon demo script (3 minutes)
1. Sign in with the demo account; point at the DEMO pill and the banner (honest about what is placeholder).
2. Dashboard, then **Create synthetic sample exam**.
3. Open it, scroll the viewer, **Run full analysis**, show probabilities, the uncertainty flag and the threshold.
4. Evidence panel: switch label, click a top slice, it opens in the viewer.
5. Chat chips: "Which slices drove the ACL score?", "What are the limits of this tool?".
6. Download the PDF. Mention the grounding check: numbers never come from the LLM's memory.
## Disclosures
- **Dataset:** MRNet (Bien et al., PLOS Medicine 2018), used under the dataset's data-use terms. This repo does not include the data.
- **Libraries:** FastAPI, SQLAlchemy, Pydantic, React, Vite, PyTorch, torchvision (ResNet18 architecture; ImageNet-pretrained initial weights from torchvision), NumPy, pandas, scikit-learn, Pillow, ReportLab, openai Python client.
- **External APIs:** None required. The LLM agent is optional and works with any OpenAI-compatible API using a key you supply. It was tested with OpenRouter (google/gemma-4-31b-it:free). Without a key, the app uses a template report and rule-based chat.
- **AI coding assistants used:** Claude (Anthropic), for debugging and parts of the code.
- **Originality / timeline:** The whole project (web app, ML pipeline and model training) was built during the hackathon period.
## Limitations
Single-centre training data; evaluation at exam level without patient identifiers; official validation split explored earlier (not a pristine test); no external validation; fast mode uses thresholds tuned on full-mode predictions, so threshold calls are only shown in full mode; uncertainty flags are heuristics, not validated. Production use would also need migrations (Alembic), rate limiting, audit logging and a real privacy and security review: uploaded exams are stored unencrypted on local disk.
 