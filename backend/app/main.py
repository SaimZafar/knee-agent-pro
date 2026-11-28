"""FastAPI entry point. Run from backend/:  uvicorn app.main:app --reload"""
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .config import get_settings
from .controllers import analyses, auth, chat, exams, system
from .database import Base, engine
from . import models  # noqa: F401  (registers tables)
from .services import engine as eng
from .services.seed import seed_demo

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    Path(settings.storage_dir).mkdir(parents=True, exist_ok=True)
    eng.init()
    if settings.seed_demo:
        seed_demo()
    yield


app = FastAPI(title=settings.app_name, version=settings.version, lifespan=lifespan,
              description="Research prototype. Not a medical device. Not for diagnosis or treatment decisions.")
app.add_middleware(CORSMiddleware, allow_origins=[o.strip().rstrip("/") for o in settings.cors_origins.split(",") if o.strip()],
                   allow_origin_regex=settings.cors_origin_regex, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for r in (auth.router, exams.router, analyses.router, chat.router, system.router):
    app.include_router(r)

# Serve the built React app (npm run build) from the same origin when it exists.
_dist = Path(settings.static_dir)
if (_dist / "index.html").exists():
    if (_dist / "assets").exists():
        app.mount("/assets", StaticFiles(directory=_dist / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Not found")
        f = (_dist / path).resolve()
        return FileResponse(f if f.is_file() and _dist.resolve() in f.parents else _dist / "index.html")
