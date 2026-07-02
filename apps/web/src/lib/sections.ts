// Secciones "en vivo" para teleprompter/práctica: posición real en compases y ticks.
// Fuente preferida: marcadores reales de la tab; respaldo: mapa de la IA (compases acumulados).
import type { ParsedTab } from './structure'
import type { SongMap } from '../types'

export interface LiveSection {
  id: string
  name: string
  color: string
  startBar: number
  endBar: number
  startTick: number
}

const PALETTE = ['#8b5cf6', '#22d3ee', '#f472b6', '#4ade80', '#fb923c', '#facc15', '#38bdf8', '#a3e635']

export function buildLiveSections(map: SongMap | null, parsed: ParsedTab | null): LiveSection[] {
  if (!parsed) return []
  const { structure, barStartTicks } = parsed
  const lastBar = structure.barCount

  const colorFor = (name: string, i: number): string => {
    const fromMap = map?.sections.find(
      (s) => s.name.toLowerCase().trim() === name.toLowerCase().trim(),
    )
    return fromMap?.color ?? PALETTE[i % PALETTE.length]
  }

  let bounds: { name: string; startBar: number }[]
  if (structure.markers.length) {
    bounds = structure.markers.map((m) => ({ name: m.text, startBar: m.bar }))
    if (bounds[0].startBar > 1) bounds.unshift({ name: 'Inicio', startBar: 1 })
  } else if (map?.sections.length) {
    let bar = 1
    bounds = map.sections.map((s) => {
      const b = { name: s.name, startBar: Math.min(s.startBar || bar, lastBar) }
      bar = b.startBar + s.bars * Math.max(1, s.repeats)
      return b
    })
  } else {
    bounds = [{ name: 'Canción completa', startBar: 1 }]
  }

  return bounds.map((b, i) => ({
    id: `${i}-${b.name}`,
    name: b.name,
    color: colorFor(b.name, i),
    startBar: b.startBar,
    endBar: (bounds[i + 1]?.startBar ?? lastBar + 1) - 1,
    startTick: barStartTicks[b.startBar - 1] ?? 0,
  }))
}

export function currentSectionIndex(sections: LiveSection[], tick: number): number {
  let idx = 0
  for (let i = 0; i < sections.length; i++) {
    if (sections[i].startTick <= tick) idx = i
    else break
  }
  return idx
}
