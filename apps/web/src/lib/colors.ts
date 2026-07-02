// Colores semánticos por TIPO de sección: el mismo tipo se ve igual en toda la
// app y en todas las canciones → mucho más fácil de reconocer de un vistazo.
// Sobrescribe el color que haya generado la IA.

interface ColorDef {
  bg: string // fondo del bloque
  text: string // texto legible encima
  label: string // nombre corto del tipo
}

const TYPES: { kw: string[]; color: ColorDef }[] = [
  { kw: ['intro', 'inicio', 'entrada'], color: { bg: '#3b82f6', text: '#fff', label: 'Intro' } },
  { kw: ['pre-coro', 'pre coro', 'precoro', 'pre-chorus', 'prechorus', 'pre'], color: { bg: '#f59e0b', text: '#1a1200', label: 'Pre-coro' } },
  { kw: ['coro', 'chorus', 'estribillo'], color: { bg: '#ef4444', text: '#fff', label: 'Coro' } },
  { kw: ['verso', 'verse', 'estrofa'], color: { bg: '#22c55e', text: '#04210f', label: 'Verso' } },
  { kw: ['puente', 'bridge'], color: { bg: '#a855f7', text: '#fff', label: 'Puente' } },
  { kw: ['solo', 'lead'], color: { bg: '#ec4899', text: '#fff', label: 'Solo' } },
  { kw: ['break', 'breakdown', 'quiebre', 'corte'], color: { bg: '#14b8a6', text: '#012a26', label: 'Breakdown' } },
  { kw: ['interludio', 'interlude', 'instrumental'], color: { bg: '#06b6d4', text: '#022' , label: 'Interludio' } },
  { kw: ['outro', 'final', 'cierre', 'ending', 'coda'], color: { bg: '#64748b', text: '#fff', label: 'Outro' } },
]

const FALLBACK: ColorDef[] = [
  { bg: '#8b5cf6', text: '#fff', label: '' },
  { bg: '#0ea5e9', text: '#fff', label: '' },
  { bg: '#f97316', text: '#1a0d00', label: '' },
  { bg: '#84cc16', text: '#12200', label: '' },
]

/** Devuelve el color semántico de una sección según su nombre. */
export function sectionColor(name: string, fallbackIndex = 0): ColorDef {
  const n = name.toLowerCase()
  for (const t of TYPES) {
    if (t.kw.some((k) => n.includes(k))) return t.color
  }
  return FALLBACK[fallbackIndex % FALLBACK.length]
}

/** Lista de tipos para una leyenda. */
export const SECTION_LEGEND = [
  TYPES[0].color, // intro
  TYPES[3].color, // verso
  TYPES[1].color, // pre-coro
  TYPES[2].color, // coro
  TYPES[4].color, // puente
  TYPES[5].color, // solo
  TYPES[8].color, // outro
]
