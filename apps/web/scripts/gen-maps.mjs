// Genera el Mapa IA de cada canción mandando la estructura REAL de su tab.
// Corre desde apps/web (usa su node_modules para alphaTab).
import * as alphaTab from '@coderline/alphatab'

const API = 'http://localhost:8000/api'

function extractStructure(bytes) {
  const score = alphaTab.importer.ScoreLoader.loadScoreFromBytes(
    new Uint8Array(bytes),
    new alphaTab.Settings(),
  )
  const markers = []
  const timeSignatures = []
  let prevSig = ''
  score.masterBars.forEach((mb, i) => {
    if (mb.section) markers.push({ bar: i + 1, text: mb.section.text || mb.section.marker })
    const sig = `${mb.timeSignatureNumerator}/${mb.timeSignatureDenominator}`
    if (sig !== prevSig) {
      timeSignatures.push({ bar: i + 1, signature: sig })
      prevSig = sig
    }
  })
  return {
    tempo: score.tempo,
    barCount: score.masterBars.length,
    markers,
    timeSignatures,
    tracks: score.tracks.map((t) => t.name),
  }
}

const songs = await (await fetch(`${API}/songs`)).json()
for (const song of songs) {
  if (song.has_map && song.title !== 'Soldier Side (Intro)') continue
  process.stdout.write(`${song.title} … `)
  let structure = null
  try {
    const tab = await fetch(`${API}/songs/${song.id}/asset/tab`)
    if (tab.ok) structure = extractStructure(await tab.arrayBuffer())
  } catch (e) {
    process.stdout.write(`(tab no parseable: ${String(e).slice(0, 60)}) `)
  }
  const resp = await fetch(`${API}/songs/${song.id}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ structure }),
  })
  if (!resp.ok) {
    console.log(`❌ ${(await resp.text()).slice(0, 100)}`)
    continue
  }
  const map = await resp.json()
  const src = structure ? `tab real (${structure.barCount} compases, ${structure.markers.length} marcadores)` : 'memoria del modelo'
  console.log(`✨ ${map.sections.length} secciones, ${map.quiz.length} quiz — ${src}`)
}
console.log('LISTO')
