import json

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db
from ..services import ai

router = APIRouter(prefix="/api/songs", tags=["ai"])


class AnalyzeRequest(BaseModel):
    structure: dict | None = None  # extraída de la tab por alphaTab en el front


@router.post("/{song_id}/analyze")
def analyze(song_id: str, body: AnalyzeRequest) -> dict:
    with db.connect() as conn:
        song = conn.execute("SELECT * FROM songs WHERE id = ?", (song_id,)).fetchone()
    if not song:
        raise HTTPException(404, "Canción no encontrada")

    meta = {
        "title": song["title"],
        "artist": song["artist"],
        "durationSec": song["duration_sec"],
    }
    try:
        song_map = ai.generate_song_map(meta, body.structure)
    except ai.AiNotConfigured as exc:
        raise HTTPException(501, str(exc)) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(502, f"La IA respondió algo no parseable: {exc}") from exc

    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO song_maps (song_id, json, updated_at) "
            "VALUES (?, ?, datetime('now'))",
            (song_id, json.dumps(song_map, ensure_ascii=False)),
        )
        conn.execute("DELETE FROM quiz_items WHERE song_id = ?", (song_id,))
        for q in song_map.get("quiz", []):
            conn.execute(
                "INSERT INTO quiz_items (song_id, section_id, question, options_json, answer)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    song_id,
                    q.get("sectionId", ""),
                    q.get("question", ""),
                    json.dumps(q.get("options", []), ensure_ascii=False),
                    q.get("answer", ""),
                ),
            )
        # cada sección entra al sistema de repaso
        for s in song_map.get("sections", []):
            conn.execute(
                "INSERT OR IGNORE INTO review_state (song_id, section_id) VALUES (?, ?)",
                (song_id, s.get("id", "")),
            )
    return song_map


@router.get("/{song_id}/map")
def get_map(song_id: str) -> dict:
    with db.connect() as conn:
        row = conn.execute("SELECT json FROM song_maps WHERE song_id = ?", (song_id,)).fetchone()
    if not row:
        raise HTTPException(404, "La canción no tiene mapa todavía — corre el análisis IA")
    return json.loads(row["json"])
