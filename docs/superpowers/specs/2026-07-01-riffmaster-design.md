# RiffMaster — Spec de diseño

**Fecha:** 2026-07-01
**Usuario:** guitarrista avanzado; dolor principal: memorizar estructura, tiempos y retención a largo plazo de canciones (repertorio inicial: 10 canciones de System of a Down).

## Objetivo

Web app local (Mac, `localhost`) que combina IA + hacks cognitivos + procesamiento de audio para aprender canciones de guitarra rápido y no olvidarlas. Arquitectura lista para evolucionar a web app en la nube.

## Los 5 modos

1. **Biblioteca** — alta de canciones: URL de YouTube → yt-dlp baja audio. Tab por dos caminos: importar archivo Guitar Pro (camino fiel, con ayuda de búsqueda) o borrador generado por IA (Demucs aísla guitarra → basic-pitch transcribe → tab editable). Cada canción guarda: audio, stems (guitarra sola / mezcla sin guitarra), tab, metadata.
2. **Estudiar** (sin guitarra) — la IA genera el **Mapa de la Canción**: timeline de bloques de colores por sección con compases y repeticiones. Mnemotecnias generadas por IA para transiciones difíciles, quizzes de estructura, cambios de compás destacados.
3. **Teleprompter** (con guitarra, manos libres) — audio sonando + tab con cursor en tiempo real (alphaTab) + mapa con sección actual iluminada + anunciador gigante "PRE-CORO EN 4...3...2...".
4. **Práctica** (con guitarra) — loop de cualquier sección, velocidad 50–100%, count-in, tocar sobre el stem "sin guitarra". Controles operables con barra espaciadora.
5. **Repaso** — repetición espaciada (SM-2 simplificado) por sección de canción. Cola diaria: "hoy toca: puente de Psycho". Fallos en quiz o autoevaluación reprograman antes.

## Pipeline de audio (local, open source)

```
YouTube URL → yt-dlp → audio.m4a
audio → Demucs (htdemucs_6s) → stems: guitar, bass, drums, vocals, other, piano
       → mezcla "sin guitarra" (todo menos guitar)
stem guitar → basic-pitch → MIDI → borrador de tab (alphaTex/GP) editable en alphaTab
```

Demucs y basic-pitch son **opcionales** (instalación pesada): la app funciona sin ellos y los ofrece como upgrade (`make setup-audio-ai`). Sin ellos, el camino es importar .gp5.

## Capa de IA

- Proveedor: **OpenRouter** (`OPENROUTER_API_KEY`), modelo configurable, default el DeepSeek más barato disponible.
- Funciones: análisis de tab/estructura → Mapa de la Canción (JSON), mnemotecnias, quizzes, coach diario.
- UX de IA visible: animaciones de "pensando" (glow/partículas), revelado progresivo del mapa, badge "✨ AI" en contenido generado.

## Arquitectura

```
riffmaster/
├── apps/
│   ├── web/          Vue 3 + Vite + TS + PrimeVue + Tailwind + alphaTab + GSAP + Pinia
│   └── api/          Python (uv, 3.11) FastAPI + yt-dlp + [demucs + basic-pitch opcionales]
│                     SQLite, jobs en background con progreso, cliente OpenRouter
├── packages/shared/  contratos API (tipos TS + JSON schemas)
├── data/             SQLite + audio + tabs (gitignored)
└── Makefile          make setup / make dev
```

- API REST JSON en `:8000`, web dev server en `:5173` con proxy.
- Jobs largos (descarga, demucs, transcripción) corren en background con tabla `jobs` (status/progress) y polling desde el front.

## Sistema visual

Tema oscuro "escenario": negros profundos, acento violeta eléctrico (#7C3AED aprox.) + cian para IA, tipografía grande, glow sutil, transiciones GSAP. Legible a distancia con guitarra puesta.

## Decisiones cerradas

- Vue (no React); PrimeVue + Tailwind (no Vuetify/Material).
- Local primero; estructura lista para nube (api desacoplado del web).
- OpenRouter + DeepSeek barato; modelo por env var.
- Tabs: importación .gp* como camino principal fiel; transcripción IA como borrador universal editable.

## Fuera de alcance (v1)

- Cuentas de usuario, despliegue en nube, transcripción perfecta, detección de audio del micrófono (scoring de ejecución), app móvil.
