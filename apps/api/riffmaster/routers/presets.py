from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db

router = APIRouter(prefix="/api", tags=["presets"])


class PresetCreate(BaseModel):
    name: str
    transpose: int = 0
    speed: int = 100


@router.get("/songs/{song_id}/presets")
def list_presets(song_id: str) -> list[dict]:
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM practice_presets WHERE song_id = ? ORDER BY created_at",
            (song_id,),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/songs/{song_id}/presets")
def create_preset(song_id: str, body: PresetCreate) -> dict:
    with db.connect() as conn:
        song = conn.execute("SELECT 1 FROM songs WHERE id = ?", (song_id,)).fetchone()
        if not song:
            raise HTTPException(404, "Canción no encontrada")
        cur = conn.execute(
            "INSERT INTO practice_presets (song_id, name, transpose, speed) VALUES (?, ?, ?, ?)",
            (song_id, body.name.strip() or "Preset", body.transpose, body.speed),
        )
        row = conn.execute(
            "SELECT * FROM practice_presets WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


@router.delete("/presets/{preset_id}")
def delete_preset(preset_id: int) -> dict:
    with db.connect() as conn:
        conn.execute("DELETE FROM practice_presets WHERE id = ?", (preset_id,))
    return {"ok": True}
