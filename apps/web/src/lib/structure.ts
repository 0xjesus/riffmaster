// Parseo headless de la tab (sin renderizar) para extraer la estructura
// que se manda a la IA y los ticks de inicio de cada compás.
import * as alphaTab from '@coderline/alphatab'
import { assetUrl } from '../api'
import type { TabStructure } from '../types'

export interface ParsedTab {
  structure: TabStructure
  barStartTicks: number[]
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

  return {
    structure: {
      tempo: score.tempo,
      barCount: score.masterBars.length,
      markers,
      timeSignatures,
      tracks: score.tracks.map((t) => t.name),
    },
    barStartTicks: score.masterBars.map((mb) => mb.start),
  }
}
