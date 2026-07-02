"""Búsqueda y descarga automática de tabs Guitar Pro desde gprotab.net.

Estrategia: derivar el slug del artista, listar sus canciones, hacer match
difuso con el título, bajar las variantes candidatas y quedarse con la mejor
(formato más nuevo y archivo más grande = más completa).
"""

import re

import httpx

from .. import config, db, jobs

BASE = "https://gprotab.net"
UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}
EXT_RANK = {".gp5": 3, ".gpx": 3, ".gp4": 2, ".gp": 2, ".gp3": 1}
MAX_CANDIDATES = 6


class TabNotFound(Exception):
    pass


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _artist_slug(artist: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", artist.lower()).strip("-")
    return slug


def _base_slug(slug: str) -> str:
    """Quita el sufijo numérico de variantes: deer-dance-2 → deer-dance."""
    return re.sub(r"-\d+$", "", slug)


def _list_artist_songs(client: httpx.Client, artist_slug: str) -> list[str]:
    r = client.get(f"{BASE}/en/tabs/{artist_slug}", headers=UA, follow_redirects=True, timeout=30)
    if r.status_code != 200:
        return []
    slugs = re.findall(rf'href="/en/tabs/{re.escape(artist_slug)}/([^"]+)"', r.text)
    return sorted(set(slugs))


def _search_songs(client: httpx.Client, query: str) -> list[tuple[str, str]]:
    """Fallback: página de búsqueda → [(artist_slug, song_slug)]."""
    r = client.get(f"{BASE}/en/search", params={"q": query}, headers=UA, follow_redirects=True, timeout=30)
    if r.status_code != 200:
        return []
    pairs = re.findall(r'href="/en/tabs/([^/"]+)/([^"]+)"', r.text)
    return list(dict.fromkeys(pairs))


def _download_variant(client: httpx.Client, artist_slug: str, song_slug: str) -> tuple[str, bytes] | None:
    try:
        r = client.get(
            f"{BASE}/en/tabs/{artist_slug}/{song_slug}?download",
            headers=UA, follow_redirects=True, timeout=30,
        )
    except httpx.HTTPError:
        return None
    if r.status_code != 200 or len(r.content) < 500:
        return None
    m = re.search(r'filename="([^"]+)"', r.headers.get("content-disposition", ""))
    if not m:
        return None
    return m.group(1), r.content


def _best_of(client: httpx.Client, artist_slug: str, slugs: list[str]) -> tuple[str, bytes] | None:
    ranked: list[tuple[int, int, str, bytes]] = []
    for slug in slugs[:MAX_CANDIDATES]:
        got = _download_variant(client, artist_slug, slug)
        if got:
            name, data = got
            ext = "." + name.rsplit(".", 1)[-1].lower()
            ranked.append((EXT_RANK.get(ext, 0), len(data), name, data))
    if not ranked:
        return None
    ranked.sort(reverse=True)
    _, _, name, data = ranked[0]
    return name, data


def find_tab(artist: str, title: str) -> tuple[str, bytes] | None:
    """Devuelve (filename, bytes) del mejor Guitar Pro, o None si no encuentra."""
    client = httpx.Client()
    norm_title = _norm(title)

    # 1) vía página del artista (más fiable para bandas conocidas)
    artist_slug = _artist_slug(artist) if artist else ""
    if artist_slug:
        songs = _list_artist_songs(client, artist_slug)
        matches = [s for s in songs if _norm(_base_slug(s)) == norm_title]
        if not matches:  # match laxo: el título contenido en el slug
            matches = [s for s in songs if norm_title and norm_title in _norm(s)]
        if matches:
            best = _best_of(client, artist_slug, matches)
            if best:
                return best

    # 2) fallback: búsqueda global
    pairs = _search_songs(client, f"{artist} {title}".strip())
    grouped: dict[str, list[str]] = {}
    for a_slug, s_slug in pairs:
        if _norm(_base_slug(s_slug)) == norm_title or (norm_title and norm_title in _norm(s_slug)):
            grouped.setdefault(a_slug, []).append(s_slug)
    for a_slug, slugs in grouped.items():
        best = _best_of(client, a_slug, slugs)
        if best:
            return best

    return None


def fetch_and_store(song_id: str, job_id: str) -> None:
    with db.connect() as conn:
        row = conn.execute("SELECT title, artist FROM songs WHERE id = ?", (song_id,)).fetchone()
    if not row:
        raise RuntimeError("Canción no encontrada")

    jobs.update(job_id, message="Buscando tab en gprotab.net…", progress=0.3)
    found = find_tab(row["artist"], row["title"])
    if not found:
        raise TabNotFound(
            f"No se encontró tab automática para '{row['artist']} - {row['title']}'. "
            "Impórtala a mano o usa los links de búsqueda."
        )

    name, data = found
    ext = "." + name.rsplit(".", 1)[-1].lower()
    song_dir = config.SONGS_DIR / song_id
    song_dir.mkdir(parents=True, exist_ok=True)
    dest = song_dir / f"tab{ext}"
    dest.write_bytes(data)

    with db.connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO assets (song_id, kind, path) VALUES (?, 'tab', ?)",
            (song_id, str(dest)),
        )
    jobs.update(job_id, message=f"Tab encontrada: {name} ({len(data) // 1024} KB)", progress=1.0)
