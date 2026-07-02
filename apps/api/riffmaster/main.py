from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config, db
from .routers import ai_router, files, jobs_router, presets, review, songs

app = FastAPI(title="RiffMaster API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

db.init_db()

app.include_router(songs.router)
app.include_router(files.router)
app.include_router(jobs_router.router)
app.include_router(ai_router.router)
app.include_router(review.router)
app.include_router(presets.router)


@app.get("/api/health")
def health() -> dict:
    extras = {}
    for mod in ("demucs", "basic_pitch"):
        try:
            __import__(mod)
            extras[mod] = True
        except ImportError:
            extras[mod] = False
    return {
        "ok": True,
        "ai_configured": bool(config.OPENROUTER_API_KEY),
        "ai_model": config.AI_MODEL,
        "extras": extras,
    }
