// Parseo headless de la tab (sin renderizar) para extraer la estructura
// que se manda a la IA y los ticks de inicio de cada compás.
import * as alphaTab from '@coderline/alphatab'
import { assetUrl } from '../api'
import type { TabStructure } from '../types'

export interface ParsedTab {
  structure: TabStructure
  barStartTicks: number[]
  /** Nota raíz de la afinación (cuerda más grave), ej. 'E', 'C', 'C#'. */
  keyRoot: string
  tuningName: string
}

const GUITAR_KW = ['guitar', 'guitarra', 'distortion', 'lead', 'rhythm', 'daron', 'overdrive', 'dist']

function guitarTrackIndex(names: string[]): number {
  const i = names.findIndex((n) => GUITAR_KW.some((k) => n.toLowerCase().includes(k)))
  return i >= 0 ? i : 0
}

export async function loadTabStructure(songId: string): Promise<ParsedTab | null> {
  const resp = await fetch(assetUrl(songId, 'tab'))
  if (!resp.ok) return null
  const bytes = new Uint8Array(await resp.arrayBuffer())

  let score: alphaTab.model.Score
  try {
    score = alphaTab.importer.ScoreLoader.loadScoreFromBytes(bytes, new alphaTab.Settings())
  } catch {
    return null
  }

  const markers: TabStructure['markers'] = []
  const timeSignatures: TabStructure['timeSignatures'] = []
  let prevSig = ''
  score.masterBars.forEach((mb, i) => {
    if (mb.section) markers.push({ bar: i + 1, text: mb.section.text || mb.section.marker })
    const sig = `${mb.timeSignatureNumerator}/${mb.timeSignatureDenominator}`
    if (sig !== prevSig) {
      timeSignatures.push({ bar: i + 1, signature: sig })
      prevSig = sig
    }
  })

  // Afinación de la pista de guitarra: nota más grave = tono base de la canción
  const names = score.tracks.map((t) => t.name)
  const gtr = score.tracks[guitarTrackIndex(names)]
  const pitches: number[] = gtr?.staves?.[0]?.tuning ?? []
  const lowest = pitches.length ? Math.min(...pitches) : null
  const keyRoot = lowest !== null ? alphaTab.model.Tuning.getTextForTuning(lowest, false) : ''
  const tuningName = gtr?.staves?.[0]?.tuningName ?? ''

  return {
    structure: {
      tempo: score.tempo,
      barCount: score.masterBars.length,
      markers,
      timeSignatures,
      tracks: names,
    },
    barStartTicks: score.masterBars.map((mb) => mb.start),
    keyRoot,
    tuningName,
  }
}
