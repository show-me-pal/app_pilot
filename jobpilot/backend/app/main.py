"""JobPilot API entrypoint."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .database import Base, engine
from .routers import applications, jobs, profile
from .sources import build_sources

settings = get_settings()

app = FastAPI(title="JobPilot API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    # Dev convenience: create tables if they don't exist.
    # In production, run schema.sql / Alembic migrations instead.
    Base.metadata.create_all(bind=engine)


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "enabled_sources": [s.name for s in build_sources(settings)],
        "llm_configured": bool(settings.anthropic_api_key),
    }


app.include_router(profile.router)
app.include_router(jobs.router)
app.include_router(applications.router)
