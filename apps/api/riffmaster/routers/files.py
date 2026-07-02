from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from .. import db

router = APIRouter(prefix="/api/songs", tags=["files"])

MEDIA_TYPES = {
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".mid": "audio/midi",
    ".gp": "application/octet-stream",
    ".gpx": "application/octet-stream",
    ".gp5": "application/octet-stream",
    ".gp4": "application/octet-stream",
    ".gp3": "application/octet-stream",
}


@router.get("/{song_id}/asset/{kind}")
def get_asset(song_id: str, kind: str) -> FileResponse:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT path FROM assets WHERE song_id = ? AND kind = ?", (song_id, kind)
        ).fetchone()
    if not row:
        raise HTTPException(404, f"La canción no tiene asset '{kind}'")
    path = Path(row["path"])
    if not path.exists():
        raise HTTPException(410, f"El archivo de '{kind}' ya no existe en disco")
    # FileResponse soporta Range → seek en el reproductor de audio
    return FileResponse(path, media_type=MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream"))
