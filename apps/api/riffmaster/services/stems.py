"""Separación de pistas con Demucs (opcional) + mezcla 'sin guitarra' con ffmpeg."""

import shutil
import subprocess
import sys
from pathlib import Path

from .. import config, db, jobs

MODEL = "htdemucs_6s"  # 6 stems: vocals, drums, bass, guitar, piano, other
STEMS = ["vocals", "drums", "bass", "guitar", "piano", "other"]


class ExtrasNotInstalled(Exception):
    pass


def _check_demucs() -> None:
    try:
        import demucs  # noqa: F401
    except ImportError as exc:
        raise ExtrasNotInstalled(
            "Demucs no está instalado. Corre: make setup-audio-ai"
        ) from exc


def separate(song_id: str, job_id: str) -> None:
    _check_demucs()
    with db.connect() as conn:
        row = conn.execute(
            "SELECT path FROM assets WHERE song_id = ? AND kind = 'audio'", (song_id,)
        ).fetchone()
    if not row:
        raise RuntimeError("La canción no tiene audio descargado todavía")
    audio = Path(row["path"])

    song_dir = config.SONGS_DIR / song_id
    out_dir = song_dir / "stems"
    jobs.update(job_id, message="Separando pistas con Demucs (esto tarda varios minutos)…", progress=0.1)

    subprocess.run(
        [sys.executable, "-m", "demucs", "-n", MODEL, "-o", str(out_dir), str(audio)],
        check=True,
        capture_output=True,
        text=True,
    )

    produced = out_dir / MODEL / audio.stem
    if not produced.is_dir():
        raise RuntimeError(f"Demucs no produjo stems en {produced}")

    with db.connect() as conn:
        for stem in STEMS:
            src = produced / f"{stem}.wav"
            if src.exists():
                dst = song_dir / f"stem_{stem}.wav"
                shutil.move(str(src), dst)
                conn.execute(
                    "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, ?, ?)",
                    (song_id, f"stem_{stem}", str(dst)),
                )

    jobs.update(job_id, message="Mezclando pista 'sin guitarra'…", progress=0.9)
    _mix_no_guitar(song_id, song_dir)
    shutil.rmtree(out_dir, ignore_errors=True)


def _mix_no_guitar(song_id: str, song_dir: Path) -> None:
    inputs = [song_dir / f"stem_{s}.wav" for s in STEMS if s != "guitar"]
    inputs = [p for p in inputs if p.exists()]
    if not inputs:
        return
    out = song_dir / "no_guitar.m4a"
    cmd = ["ffmpeg", "-y"]
    for p in inputs:
        cmd += ["-i", str(p)]
    cmd += [
        "-filter_complex",
        f"amix=inputs={len(inputs)}:normalize=0",
        "-c:a", "aac", "-b:a", "192k",
        str(out),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, 'no_guitar', ?)",
            (song_id, str(out)),
        )
