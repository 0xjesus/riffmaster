"""Runner de jobs en background sobre un pool de hilos + tabla jobs."""

import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

from . import db

_pool = ThreadPoolExecutor(max_workers=2)


def create_job(song_id: str, kind: str, work: Callable[[str], None]) -> str:
    """Registra un job y lo ejecuta en background.

    `work` recibe el job_id y debe reportar avance con `update`.
    """
    job_id = uuid.uuid4().hex
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO jobs (id, song_id, kind) VALUES (?, ?, ?)",
            (job_id, song_id, kind),
        )

    def runner() -> None:
        update(job_id, status="running")
        try:
            work(job_id)
            update(job_id, status="done", progress=1.0)
        except Exception as exc:  # noqa: BLE001 — el job reporta cualquier fallo
            traceback.print_exc()
            update(job_id, status="error", message=str(exc)[:500])

    _pool.submit(runner)
    return job_id


def update(job_id: str, *, status: str | None = None, progress: float | None = None,
           message: str | None = None) -> None:
    sets, params = ["updated_at = datetime('now')"], []
    if status is not None:
        sets.append("status = ?")
        params.append(status)
    if progress is not None:
        sets.append("progress = ?")
        params.append(progress)
    if message is not None:
        sets.append("message = ?")
        params.append(message)
    params.append(job_id)
    with db.connect() as conn:
        conn.execute(f"UPDATE jobs SET {', '.join(sets)} WHERE id = ?", params)


def get(job_id: str) -> dict | None:
    with db.connect() as conn:
        row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(row) if row else None
