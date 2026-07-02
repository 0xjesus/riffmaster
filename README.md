# 🎸 RiffMaster

Apréndete cualquier canción de guitarra **rápido y para siempre**: IA + hacks cognitivos + tablaturas interactivas + audio de YouTube, todo local en tu Mac.

## Qué hace

- **Biblioteca** — pega una URL de YouTube y RiffMaster baja el audio (yt-dlp). Importa la tab Guitar Pro (.gp3–.gp5/.gpx/.gp) o genera un borrador con IA (Demucs aísla la guitarra, basic-pitch la transcribe).
- **Estudiar** — la IA (OpenRouter/DeepSeek) genera el *Mapa de la Canción*: timeline visual de secciones, repeticiones, cambios de compás, mnemotecnias y quizzes.
- **Teleprompter** — modo manos libres: la canción suena, la tab corre con cursor (alphaTab) y un anunciador gigante te avisa "PRE-CORO EN 4...3...2...".
- **Práctica** — loop de cualquier sección, velocidad 50–100%, count-in, toca sobre la pista "sin guitarra".
- **Repaso** — repetición espaciada por sección: la app te dice cada día qué repasar para que no se te borre nada.

## Requisitos

- macOS con [Homebrew](https://brew.sh)
- Node ≥ 22 + [pnpm](https://pnpm.io)
- [uv](https://docs.astral.sh/uv/) (gestiona Python 3.11 solo)
- ffmpeg (`brew install ffmpeg`)
- API key de [OpenRouter](https://openrouter.ai/keys)

## Arranque

```bash
make setup            # instala deps de web y api
cp apps/api/.env.example apps/api/.env   # pon tu OPENROUTER_API_KEY
make dev              # levanta api (:8000) + web (:5173)
```

Abre http://localhost:5173 🤘

Opcional (pesado, ~3 GB — separación de pistas y transcripción IA):

```bash
make setup-audio-ai
```

## Estructura

```
apps/web/   Vue 3 + Vite + TS + PrimeVue + Tailwind + alphaTab + GSAP
apps/api/   Python 3.11 (uv) + FastAPI + yt-dlp + SQLite [+ demucs + basic-pitch]
data/       DB y media locales (gitignored)
docs/       spec y plan de implementación
```
