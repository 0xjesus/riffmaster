import json

from fastapi.testclient import TestClient

from riffmaster import db
from riffmaster.main import app

client = TestClient(app)


def _insert_song(song_id: str = "abc123") -> str:
    with db.connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO songs (id, title, artist) VALUES (?, 'Psycho', 'System of a Down')",
            (song_id,),
        )
    return song_id


def test_health():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ok"] is True
    assert "extras" in body


def test_list_songs_empty_ok():
    resp = client.get("/api/songs")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


def test_get_missing_song_404():
    assert client.get("/api/songs/nope").status_code == 404


def test_upload_tab_rejects_bad_extension():
    song_id = _insert_song()
    resp = client.post(
        f"/api/songs/{song_id}/tab",
        files={"file": ("cancion.pdf", b"fake", "application/pdf")},
    )
    assert resp.status_code == 400


def test_upload_tab_accepts_gp5_and_serves_it():
    song_id = _insert_song()
    resp = client.post(
        f"/api/songs/{song_id}/tab",
        files={"file": ("cancion.gp5", b"GPDATA", "application/octet-stream")},
    )
    assert resp.status_code == 200
    served = client.get(f"/api/songs/{song_id}/asset/tab")
    assert served.status_code == 200
    assert served.content == b"GPDATA"


def test_review_flow(monkeypatch):
    song_id = _insert_song("srs-song")
    with db.connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO review_state (song_id, section_id) VALUES (?, 'intro')",
            (song_id,),
        )
        conn.execute(
            "INSERT INTO quiz_items (song_id, section_id, question, options_json, answer)"
            " VALUES (?, 'intro', '¿Qué sigue del intro?', ?, 'Verso')",
            (song_id, json.dumps(["Verso", "Coro"])),
        )

    queue = client.get("/api/review/today").json()
    ours = [q for q in queue if q["song_id"] == song_id]
    assert len(ours) == 1
    assert ours[0]["quiz"][0]["answer"] == "Verso"

    resp = client.post(
        "/api/review/rate",
        json={"song_id": song_id, "section_id": "intro", "rating": 2},
    )
    assert resp.status_code == 200
    assert resp.json()["interval_days"] == 1.0

    # ya no está vencida hoy
    queue = client.get("/api/review/today").json()
    assert not [q for q in queue if q["song_id"] == song_id]


def test_practice_presets_crud():
    song_id = _insert_song("preset-song")
    # crear
    resp = client.post(
        f"/api/songs/{song_id}/presets",
        json={"name": "Medio tono abajo", "transpose": -1, "speed": 80},
    )
    assert resp.status_code == 200
    preset = resp.json()
    assert preset["transpose"] == -1 and preset["speed"] == 80

    # listar
    listed = client.get(f"/api/songs/{song_id}/presets").json()
    assert any(p["name"] == "Medio tono abajo" for p in listed)

    # borrar
    assert client.delete(f"/api/presets/{preset['id']}").status_code == 200
    assert not client.get(f"/api/songs/{song_id}/presets").json()


def test_preset_on_missing_song_404():
    assert client.post("/api/songs/nope/presets", json={"name": "x"}).status_code == 404


def test_analyze_with_mocked_ai(monkeypatch):
    from riffmaster.services import ai

    fake_map = {
        "sections": [
            {"id": "intro", "name": "Intro", "color": "#7C3AED", "startBar": 1,
             "bars": 8, "repeats": 1, "timeSignature": "4/4", "notes": "", "mnemonic": "ocho y entra"}
        ],
        "warnings": [],
        "quiz": [
            {"question": "¿Cuántos compases dura el intro?", "options": ["4", "8"],
             "answer": "8", "sectionId": "intro"}
        ],
    }
    monkeypatch.setattr(ai, "chat", lambda messages, temperature=0.4: json.dumps(fake_map))

    song_id = _insert_song("ai-song")
    resp = client.post(f"/api/songs/{song_id}/analyze", json={"structure": None})
    assert resp.status_code == 200
    assert resp.json()["sections"][0]["id"] == "intro"

    stored = client.get(f"/api/songs/{song_id}/map")
    assert stored.status_code == 200
    assert stored.json()["quiz"][0]["answer"] == "8"

    # las secciones entraron al sistema de repaso
    queue = client.get("/api/review/today").json()
    assert [q for q in queue if q["song_id"] == song_id and q["section_id"] == "intro"]
