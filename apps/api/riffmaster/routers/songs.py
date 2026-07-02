import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from pydantic import BaseModel

from .. import config, db, jobs
from ..services import stems, tabfinder, transcribe, youtube

router = APIRouter(prefix="/api/songs", tags=["songs"])

TAB_EXTENSIONS = {".gp", ".gpx", ".gp5", ".gp4", ".gp3"}


class SongCreate(BaseModel):
    youtube_url: str
    title: str = ""
    artist: str = ""


def _song_or_404(song_id: str) -> dict:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM songs WHERE id = ?", (song_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Canción no encontrada")
    return dict(row)


def _with_assets(song: dict) -> dict:
    with db.connect() as conn:
        assets = conn.execute(
            "SELECT kind, path FROM assets WHERE song_id = ?", (song["id"],)
        ).fetchall()
        has_map = conn.execute(
            "SELECT 1 FROM song_maps WHERE song_id = ?", (song["id"],)
        ).fetchone()
    song["assets"] = sorted(a["kind"] for a in assets)
    song["has_map"] = bool(has_map)
    return song


@router.get("")
def list_songs() -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM songs ORDER BY created_at DESC").fetchall()
    return [_with_assets(dict(r)) for r in rows]


@router.get("/{song_id}")
def get_song(song_id: str) -> dict:
    return _with_assets(_song_or_404(song_id))


@router.post("")
def create_song(body: SongCreate) -> dict:
    meta = {}
    try:
        meta = youtube.probe(body.youtube_url)
    except Exception:  # noqa: BLE001 — metadata es opcional, la descarga real avisará
        pass

    song_id = uuid.uuid4().hex[:12]
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO songs (id, title, artist, youtube_url, youtube_id, thumbnail_url, duration_sec)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                song_id,
                body.title or meta.get("title") or "Sin título",
                body.artist or meta.get("artist") or "",
                body.youtube_url,
                meta.get("youtube_id", ""),
                meta.get("thumbnail_url", ""),
                meta.get("duration_sec", 0),
            ),
        )

    job_id = jobs.create_job(
        song_id, "download",
        lambda jid: youtube.download_audio(song_id, body.youtube_url, jid),
    )
    # en paralelo, intentar conseguir la tab automáticamente (no bloquea el audio)
    tab_job = jobs.create_job(song_id, "findtab", lambda jid: tabfinder.fetch_and_store(song_id, jid))
    return {**_song_or_404(song_id), "job_id": job_id, "tab_job_id": tab_job}


@router.delete("/{song_id}")
def delete_song(song_id: str) -> dict:
    _song_or_404(song_id)
    with db.connect() as conn:
        conn.execute("DELETE FROM songs WHERE id = ?", (song_id,))
    song_dir = config.SONGS_DIR / song_id
    if song_dir.is_dir():
        import shutil

        shutil.rmtree(song_dir, ignore_errors=True)
    return {"ok": True}


@router.post("/{song_id}/tab")
async def upload_tab(song_id: str, file: UploadFile) -> dict:
    _song_or_404(song_id)
    ext = Path(file.filename or "").suffix.lower()
    if ext not in TAB_EXTENSIONS:
        raise HTTPException(400, f"Formato no soportado: {ext}. Usa {sorted(TAB_EXTENSIONS)}")

    song_dir = config.SONGS_DIR / song_id
    song_dir.mkdir(parents=True, exist_ok=True)
    dest = song_dir / f"tab{ext}"
    dest.write_bytes(await file.read())

    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, 'tab', ?)",
            (song_id, str(dest)),
        )
    return {"ok": True, "kind": "tab"}


@router.post("/{song_id}/find-tab")
def find_tab_now(song_id: str) -> dict:
    _song_or_404(song_id)
    job_id = jobs.create_job(song_id, "findtab", lambda jid: tabfinder.fetch_and_store(song_id, jid))
    return {"job_id": job_id}


@router.post("/{song_id}/stems")
def make_stems(song_id: str) -> dict:
    _song_or_404(song_id)
    try:
        stems._check_demucs()
    except stems.ExtrasNotInstalled as exc:
        raise HTTPException(501, str(exc)) from exc
    job_id = jobs.create_job(song_id, "stems", lambda jid: stems.separate(song_id, jid))
    return {"job_id": job_id}


@router.post("/{song_id}/transcribe")
def make_transcription(song_id: str) -> dict:
    _song_or_404(song_id)
    try:
        import basic_pitch  # noqa: F401
    except ImportError as exc:
        raise HTTPException(501, "basic-pitch no está instalado. Corre: make setup-audio-ai") from exc
    job_id = jobs.create_job(
        song_id, "transcribe", lambda jid: transcribe.transcribe_guitar(song_id, jid)
    )
    return {"job_id": job_id}
