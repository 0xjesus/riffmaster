"""Descarga de audio de YouTube con yt-dlp."""

from pathlib import Path

from .. import config, db, jobs


def probe(url: str) -> dict:
    """Metadata sin descargar: título, artista probable, duración, thumbnail."""
    import yt_dlp

    with yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True}) as ydl:
        info = ydl.extract_info(url, download=False)
    return {
        "title": info.get("track") or info.get("title") or "",
        "artist": info.get("artist") or info.get("uploader") or "",
        "youtube_id": info.get("id") or "",
        "thumbnail_url": info.get("thumbnail") or "",
        "duration_sec": float(info.get("duration") or 0),
    }


def download_audio(song_id: str, url: str, job_id: str) -> Path:
    import yt_dlp

    song_dir = config.SONGS_DIR / song_id
    song_dir.mkdir(parents=True, exist_ok=True)
    out = song_dir / "audio.m4a"

    def hook(d: dict) -> None:
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            done = d.get("downloaded_bytes") or 0
            if total:
                jobs.update(job_id, progress=min(0.95, done / total))

    opts = {
        "format": "bestaudio[ext=m4a]/bestaudio/best",
        "outtmpl": str(song_dir / "audio.%(ext)s"),
        "postprocessors": [
            {"key": "FFmpegExtractAudio", "preferredcodec": "m4a"},
        ],
        "progress_hooks": [hook],
        "quiet": True,
        "no_warnings": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])

    if not out.exists():
        raise RuntimeError("yt-dlp terminó pero no se encontró audio.m4a")

    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, 'audio', ?)",
            (song_id, str(out)),
        )
    return out
