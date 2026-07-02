"""Transcripción guitarra → MIDI con basic-pitch (opcional).

El MIDI resultante se sirve al front, que lo carga en alphaTab como borrador editable.
"""

from pathlib import Path

from .. import config, db, jobs


class ExtrasNotInstalled(Exception):
    pass


def transcribe_guitar(song_id: str, job_id: str) -> Path:
    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict
    except ImportError as exc:
        raise ExtrasNotInstalled(
            "basic-pitch no está instalado. Corre: make setup-audio-ai"
        ) from exc

    with db.connect() as conn:
        row = conn.execute(
            "SELECT path FROM assets WHERE song_id = ? AND kind IN ('stem_guitar', 'audio') "
            "ORDER BY CASE kind WHEN 'stem_guitar' THEN 0 ELSE 1 END LIMIT 1",
            (song_id,),
        ).fetchone()
    if not row:
        raise RuntimeError("La canción no tiene audio para transcribir")

    source = Path(row["path"])
    jobs.update(job_id, message=f"Transcribiendo {source.name} con basic-pitch…", progress=0.2)

    _, midi_data, _ = predict(str(source), ICASSP_2022_MODEL_PATH)

    out = config.SONGS_DIR / song_id / "transcription.mid"
    midi_data.write(str(out))

    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, 'tab_midi', ?)",
            (song_id, str(out)),
        )
    return out
