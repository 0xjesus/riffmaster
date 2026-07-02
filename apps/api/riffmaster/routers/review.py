import json
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from .. import db
from ..services import srs

router = APIRouter(prefix="/api/review", tags=["review"])


@router.get("/today")
def today_queue() -> list[dict]:
    """Secciones vencidas hoy, con su canción y (si hay) preguntas de quiz."""
    with db.connect() as conn:
        rows = conn.execute(
            """
            SELECT r.*, s.title, s.artist
            FROM review_state r JOIN songs s ON s.id = r.song_id
            WHERE r.due_date <= ?
            ORDER BY r.due_date, r.ease
            """,
            (date.today().isoformat(),),
        ).fetchall()
        items = []
        for r in rows:
            quiz = conn.execute(
                "SELECT question, options_json, answer FROM quiz_items "
                "WHERE song_id = ? AND section_id = ?",
                (r["song_id"], r["section_id"]),
            ).fetchall()
            item = dict(r)
            item["quiz"] = [
                {
                    "question": q["question"],
                    "options": json.loads(q["options_json"]),
                    "answer": q["answer"],
                }
                for q in quiz
            ]
            items.append(item)
    return items


class RateRequest(BaseModel):
    song_id: str
    section_id: str
    rating: int  # 0-3


@router.post("/rate")
def rate_section(body: RateRequest) -> dict:
    with db.connect() as conn:
        row = conn.execute(
            "SELECT * FROM review_state WHERE song_id = ? AND section_id = ?",
            (body.song_id, body.section_id),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Sección no registrada en repaso")

        item = srs.ReviewItem(
            ease=row["ease"],
            interval_days=row["interval_days"],
            reps=row["reps"],
            lapses=row["lapses"],
        )
        try:
            updated = srs.rate(item, body.rating)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

        due = date.today() + timedelta(days=updated.interval_days)
        conn.execute(
            "UPDATE review_state SET ease = ?, interval_days = ?, reps = ?, lapses = ?,"
            " last_rating = ?, due_date = ? WHERE id = ?",
            (
                updated.ease,
                updated.interval_days,
                updated.reps,
                updated.lapses,
                body.rating,
                due.isoformat(),
                row["id"],
            ),
        )
    return {"due_date": due.isoformat(), "interval_days": updated.interval_days, "ease": updated.ease}
