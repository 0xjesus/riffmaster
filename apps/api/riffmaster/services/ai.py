"""Cliente OpenRouter + generación del Mapa de la Canción."""

import json
import re

import httpx

from .. import config

SYSTEM_PROMPT = """Eres un coach experto en memorización de canciones para guitarristas avanzados.
Recibes la estructura extraída de una tablatura (compases, marcadores, tempos, compases de amalgama)
o, si no hay tab, solo metadata de la canción. Produces un "Mapa de la Canción" para memorizar
estructura y tiempos, con hacks cognitivos.

Responde SOLO con un objeto JSON válido, sin markdown, con esta forma exacta:
{
  "sections": [
    {
      "id": "kebab-case-unico",
      "name": "Intro",
      "color": "#7C3AED",
      "startBar": 1,
      "bars": 8,
      "repeats": 2,
      "timeSignature": "4/4",
      "notes": "qué pasa musicalmente y cómo reconocer la entrada",
      "mnemonic": "mnemotecnia corta y memorable en español para recordar qué viene y cuánto dura"
    }
  ],
  "warnings": ["avisos de cambios de compás/tempo raros, con el compás exacto"],
  "quiz": [
    {
      "question": "¿Qué sección viene después del segundo coro?",
      "options": ["Puente", "Verso 3", "Solo", "Outro"],
      "answer": "Puente",
      "explanation": "Por qué es esa y no las otras: pista concreta para reconocerlo y recordarlo.",
      "sectionId": "id-de-la-seccion-que-evalua"
    }
  ]
}

Reglas:
- Colores: paleta oscura vibrante, un color por tipo de sección (intro/verso/coro/puente/solo/outro).
- Mnemotecnias: concretas, visuales, en español, máximo 15 palabras.
- Quiz: 5-10 preguntas que ataquen transiciones y conteos (dónde entra qué, cuántas repeticiones).
- explanation: OBLIGATORIA en cada pregunta. Explica en español por qué la respuesta correcta lo es
  (y por qué las otras no), dando una pista musical concreta para reconocer/recordar el momento.
  Máximo 30 palabras. Es lo que convierte el quiz en aprendizaje, no en adivinanza.
- Si solo hay metadata (sin tab): la mayoría de las canciones que recibirás son de artistas
  conocidos que SÍ están en tu conocimiento. En ese caso DEBES generar el mapa completo desde tu
  memoria de la canción (estructura típica de la grabación de estudio) y agregar a warnings:
  "Mapa aproximado generado sin tab — importa el .gp5 para compases exactos". Los startBar/bars
  pueden ser estimados. Solo devuelve sections=[] si de verdad no tienes idea de la canción.
"""


class AiNotConfigured(Exception):
    pass


def chat(messages: list[dict], temperature: float = 0.4) -> str:
    if not config.OPENROUTER_API_KEY:
        raise AiNotConfigured("Falta OPENROUTER_API_KEY en apps/api/.env")
    resp = httpx.post(
        config.OPENROUTER_URL,
        headers={
            "Authorization": f"Bearer {config.OPENROUTER_API_KEY}",
            "HTTP-Referer": "http://localhost:5173",
            "X-Title": "RiffMaster",
        },
        json={
            "model": config.AI_MODEL,
            "messages": messages,
            "temperature": temperature,
        },
        timeout=120,
    )
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def extract_json(text: str) -> dict:
    """Saca el primer objeto JSON del texto (los LLM a veces envuelven en ```json)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return json.loads(fenced.group(1))
    start = text.find("{")
    if start == -1:
        raise ValueError("La respuesta de la IA no contiene JSON")
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("JSON incompleto en la respuesta de la IA")


def generate_song_map(meta: dict, structure: dict | None) -> dict:
    user_content = {"song": meta, "tabStructure": structure}
    raw = chat(
        [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": json.dumps(user_content, ensure_ascii=False)},
        ]
    )
    song_map = extract_json(raw)
    song_map.setdefault("sections", [])
    song_map.setdefault("warnings", [])
    song_map.setdefault("quiz", [])
    return song_map
