# RiffMaster MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** App local funcional: alta de canción por YouTube, import de tab Guitar Pro, mapa de canción por IA (OpenRouter/DeepSeek), modos Estudiar/Teleprompter/Práctica/Repaso con alphaTab, y repetición espaciada por sección.

**Architecture:** Monorepo con `apps/api` (FastAPI + SQLite + jobs background) y `apps/web` (Vue 3 + PrimeVue + Tailwind + alphaTab + GSAP). Front habla con API por REST + polling de jobs. Demucs/basic-pitch opcionales y perezosos.

**Tech Stack:** Python 3.11 (uv), FastAPI, sqlite3, yt-dlp, httpx; Vue 3, Vite, TypeScript, PrimeVue 4, Tailwind 4, @coderline/alphatab, GSAP, Pinia.

## Global Constraints

- Python de la API: 3.11 (compat demucs/basic-pitch); gestor: uv.
- Node ≥ 22, gestor: pnpm.
- Demucs y basic-pitch NUNCA son imports duros: import perezoso dentro del job, error claro si no instalados.
- `OPENROUTER_API_KEY` por env (.env en apps/api, gitignored). Modelo default: `deepseek/deepseek-chat-v3.1` configurable por `RIFFMASTER_AI_MODEL`.
- Todos los paths de datos bajo `data/` (gitignored) — DB en `data/riffmaster.db`, media en `data/songs/<id>/`.
- API en :8000, web en :5173 con proxy `/api` → :8000.

---

### Task 1: Esqueleto del repo
Makefile (setup/dev/test), .gitignore, README, .env.example. Commit.

### Task 2: API base + DB
`apps/api` con uv (pyproject). `db.py`: sqlite3 con schema (songs, assets, jobs, song_maps, quiz_items, review_state). `main.py`: FastAPI + CORS + routers. Tests de schema con pytest. Endpoints `GET /api/health`.

### Task 3: Canciones + descarga YouTube
`routers/songs.py`: CRUD canciones. `services/youtube.py`: yt-dlp (API Python) baja bestaudio → m4a a `data/songs/<id>/audio.m4a`, registra asset. Job en background (ThreadPoolExecutor + tabla jobs con progreso via progress_hooks). `routers/jobs.py`: `GET /api/jobs/{id}`. `routers/files.py`: sirve media con soporte Range (audio streaming).

### Task 4: Import de tab + búsqueda asistida
`POST /api/songs/{id}/tab` (upload .gp3/.gp4/.gp5/.gpx/.gp, guarda asset). `GET /api/songs/{id}/tab` lo sirve binario. Links de búsqueda asistida (Songsterr/Google) generados en el front.

### Task 5: Capa IA (OpenRouter)
`services/ai.py`: cliente httpx a OpenRouter chat/completions, JSON-mode robusto (extrae primer bloque JSON). `routers/ai.py`: `POST /api/songs/{id}/analyze` — recibe estructura extraída de la tab (el front la extrae con alphaTab y la manda como JSON) o metadata solo-audio; produce SongMap JSON {sections:[{id,name,color,startBar,bars,repeats,timeSignature,notes,mnemonic}], warnings, quiz:[{question,options,answer,sectionId}]}; guarda en song_maps y quiz_items. Test con respuesta mockeada.

### Task 6: Repetición espaciada
`services/srs.py`: SM-2 simplificado (ease 1.3–2.8, intervalos 0/1/3/7... días, rating 0–3). `routers/review.py`: `GET /api/review/today`, `POST /api/review/{section}/rate`. Tests pytest de la curva.

### Task 7: Stems + transcripción (opcional, lazy)
`services/stems.py`: demucs htdemucs_6s por subprocess si instalado; genera además mezcla no_guitar con ffmpeg. `services/transcribe.py`: basic-pitch → MIDI. Endpoints crean jobs; error 501 claro si extras no instalados. `make setup-audio-ai`.

### Task 8: Web scaffold
Vite + Vue3 + TS, Tailwind 4, PrimeVue 4 con preset dark custom (violeta/cian), Pinia, Router, layout base (sidebar modos + página), tokens de diseño, proxy /api.

### Task 9: Biblioteca
LibraryView: grid de tarjetas de canción (portada = thumbnail YouTube), diálogo "Agregar canción" (URL + título/artista autodetectados), barra de progreso del job de descarga, dropzone para subir tab, links de búsqueda de tab, botones stems/transcribir si extras.

### Task 10: Componente TabViewer (alphaTab)
Wrapper Vue de @coderline/alphatab: carga tab desde API, player con soundfont, cursor, velocidad, loop por rango de compases, count-in, metrónomo; extrae estructura (secciones/marcadores/compases) para mandarla a `analyze`.

### Task 11: Modo Estudiar
StudyView: Mapa de la Canción (timeline de bloques por sección, GSAP reveal), mnemotecnias con badge ✨, avisos de compases raros, quiz interactivo (alimenta ratings al SRS). Animación "IA pensando" durante analyze.

### Task 12: Modo Teleprompter
TeleprompterView: audio original (o stem) + tab con cursor sincronizado por tempo + mapa iluminado + anunciador gigante "SECCIÓN EN 4-3-2-1" usando el SongMap; fullscreen, manos libres.

### Task 13: Modo Práctica
PracticeView: selector de sección desde el mapa → loop alphaTab con velocidad 50–100%, count-in, elegir pista (original / sin guitarra / guitarra sola), espaciobarra = play/pausa, teclas ←/→ sección.

### Task 14: Modo Repaso
ReviewView: cola del día desde `/api/review/today`, tarjeta por ítem (quiz o "tócala y autoevalúa"), botones 0–3 que alimentan SRS, racha diaria.

### Task 15: Pulido + verificación end-to-end
make dev levanta ambos; flujo completo con una canción real; README con guía de uso; screenshots.
