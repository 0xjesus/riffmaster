<script setup lang="ts">
// Wrapper Vue de alphaTab: carga la tab de la canción, reproduce con cursor,
// permite loop por compases y velocidad. Expone la estructura de la partitura
// (marcadores/compases/tempos) para mandarla a la IA.
import { onMounted, onUnmounted, ref } from 'vue'
import * as alphaTab from '@coderline/alphatab'
import { assetUrl } from '../api'
import type { TabStructure, TuningInfo } from '../types'

const props = defineProps<{ songId: string }>()
const emit = defineEmits<{
  loaded: [structure: TabStructure, barStartTicks: number[]]
  noTab: []
  position: [pos: { tick: number; endTick: number; timeMs: number; endTimeMs: number }]
  playing: [isPlaying: boolean]
  tuning: [info: TuningInfo]
}>()

// Afinación de una pista (de grave a agudo) → nombre + notas legibles.
function readTuning(track: alphaTab.model.Track): TuningInfo {
  const staff = track.staves?.[0]
  const pitches: number[] = staff?.tuning ?? []
  if (!pitches.length) return { name: '', notes: [] }
  const notes = [...pitches]
    .reverse() // alphaTab guarda de agudo→grave; mostramos grave→agudo
    .map((p) => alphaTab.model.Tuning.getTextForTuning(p, false))
  return { name: staff?.tuningName ?? '', notes }
}

const host = ref<HTMLElement>()
const scroller = ref<HTMLElement>()
const ready = ref(false)
const error = ref('')
const tracks = ref<{ index: number; name: string }[]>([])
const activeTrack = ref(0)

let api: alphaTab.AlphaTabApi | undefined
let barStartTicks: number[] = []

// Elige la pista de guitarra más probable (o la primera) para no encimar
// todos los instrumentos al abrir.
function pickDefaultTrack(names: string[]): number {
  const kw = ['guitar', 'guitarra', 'distortion', 'lead', 'rhythm', 'daron', 'overdrive']
  const found = names.findIndex((n) => kw.some((k) => n.toLowerCase().includes(k)))
  return found >= 0 ? found : 0
}

onMounted(async () => {
  api = new alphaTab.AlphaTabApi(host.value!, {
    core: {
      fontDirectory: '/alphatab/font/',
      scriptFile: '/alphatab/alphaTab.min.js',
    },
    player: {
      playerMode: alphaTab.PlayerMode.EnabledAutomatic,
      soundFont: '/alphatab/soundfont/sonivox.sf3',
      scrollElement: scroller.value,
      scrollOffsetY: -60,
    },
    display: {
      resources: {
        mainGlyphColor: '#e8e8f2',
        secondaryGlyphColor: '#9a9ab0',
        staffLineColor: '#44445c',
        barSeparatorColor: '#6b6b85',
        barNumberColor: '#8b5cf6',
        scoreInfoColor: '#e8e8f2',
      },
    },
  } as never)

  api.scoreLoaded.on((score) => {
    barStartTicks = score.masterBars.map((mb) => mb.start)
    const names = score.tracks.map((t) => t.name || `Pista ${t.index + 1}`)
    tracks.value = names.map((name, index) => ({ index, name }))
    // Arrancar mostrando solo una pista (guitarra si la hay), no todas encimadas.
    activeTrack.value = pickDefaultTrack(names)
    const def = score.tracks[activeTrack.value]
    if (def) {
      api!.renderTracks([def])
      emit('tuning', readTuning(def))
    }
    const markers: TabStructure['markers'] = []
    const timeSignatures: TabStructure['timeSignatures'] = []
    let prevSig = ''
    score.masterBars.forEach((mb, i) => {
      if (mb.section) {
        markers.push({ bar: i + 1, text: mb.section.text || mb.section.marker })
      }
      const sig = `${mb.timeSignatureNumerator}/${mb.timeSignatureDenominator}`
      if (sig !== prevSig) {
        timeSignatures.push({ bar: i + 1, signature: sig })
        prevSig = sig
      }
    })
    emit(
      'loaded',
      {
        tempo: score.tempo,
        barCount: score.masterBars.length,
        markers,
        timeSignatures,
        tracks: score.tracks.map((t) => t.name),
      },
      barStartTicks,
    )
  })

  api.renderFinished.on(() => {
    ready.value = true
    // el MIDI se regenera al renderizar y resetea la transposición → reaplicarla
    if (currentTranspose !== 0) applyPlayerTranspose(currentTranspose)
  })
  api.playerPositionChanged.on((e) =>
    emit('position', {
      tick: e.currentTick,
      endTick: e.endTick,
      timeMs: e.currentTime,
      endTimeMs: e.endTime,
    }),
  )
  api.playerStateChanged.on((e) => emit('playing', e.state === 1))
  api.error.on((e) => (error.value = String(e.message ?? e)))

  try {
    const resp = await fetch(assetUrl(props.songId, 'tab'))
    if (!resp.ok) {
      emit('noTab')
      return
    }
    api.load(new Uint8Array(await resp.arrayBuffer()))
  } catch {
    emit('noTab')
  }
})

onUnmounted(() => api?.destroy())

function playPause() {
  api?.playPause()
}
function stop() {
  api?.stop()
}
function setSpeed(speed: number) {
  if (api) api.playbackSpeed = speed
}
function setMetronome(on: boolean) {
  if (api) api.metronomeVolume = on ? 1 : 0
}
function setCountIn(on: boolean) {
  if (api) api.countInVolume = on ? 1 : 0
}
/** Loop de compases [startBar, endBar] (1-indexados, inclusive). */
function setLoop(startBar: number, endBar: number) {
  if (!api || !barStartTicks.length) return
  const startTick = barStartTicks[startBar - 1] ?? 0
  const endTick = barStartTicks[endBar] ?? api.tickPosition + 1e9
  api.isLooping = true
  api.playbackRange = { startTick, endTick }
  api.tickPosition = startTick
}
function clearLoop() {
  if (!api) return
  api.isLooping = false
  api.playbackRange = null
}
function seekToBar(bar: number) {
  if (!api || !barStartTicks.length) return
  api.tickPosition = barStartTicks[bar - 1] ?? 0
}
function setTrack(index: number) {
  if (!api?.score) return
  const track = api.score.tracks[index]
  if (track) {
    activeTrack.value = index
    api.renderTracks([track])
    emit('tuning', readTuning(track))
  }
}
let currentTranspose = 0

/** Aplica la transposición al sintetizador en vivo (todas las pistas, no percusión). */
function applyPlayerTranspose(semitones: number) {
  const map = new Map<number, number>()
  for (let ch = 0; ch < 16; ch++) map.set(ch, semitones)
  const player = api?.player
  // eslint-disable-next-line no-console
  console.log('[RiffMaster] transponer', semitones, 'st · player listo:', !!player)
  if (!player) return
  try {
    player.applyTranspositionPitches(map)
  } catch (e) {
    // eslint-disable-next-line no-console
    console.error('[RiffMaster] applyTranspositionPitches falló:', e)
  }
}

/**
 * Transpone N semitonos (±).
 * @param moveFrets true = mueve también los trastes de la tab (baja tono y pisadas);
 *   false = deja las pisadas igual y solo baja el sonido (como afinar más grave).
 *
 * Clave: en modo "solo sonido" NO renderizamos, porque render() recarga el MIDI,
 * resetea la transposición del sintetizador y corta el audio si está sonando.
 * El audio siempre lo maneja el sintetizador en vivo (aplyPlayerTranspose).
 */
function setTranspose(semitones: number, moveFrets: boolean) {
  if (!api?.score) return
  currentTranspose = semitones
  const desiredVisual = moveFrets ? semitones : 0
  const currentVisual = api.settings.notation.transpositionPitches?.[0] ?? 0
  if (currentVisual !== desiredVisual) {
    api.settings.notation.transpositionPitches = new Array(api.score.tracks.length).fill(desiredVisual)
    api.updateSettings()
    api.render() // renderFinished reaplicará la transposición de audio
  }
  applyPlayerTranspose(semitones)
}
function onSelectTrack(e: Event) {
  setTrack(Number((e.target as HTMLSelectElement).value))
}

defineExpose({
  playPause,
  stop,
  setSpeed,
  setMetronome,
  setCountIn,
  setLoop,
  clearLoop,
  seekToBar,
  setTrack,
  setTranspose,
})
</script>

<template>
  <div class="relative h-full w-full">
    <div
      v-if="!ready && !error"
      class="absolute inset-0 z-10 flex items-center justify-center bg-stage-950/70 text-sm text-ink-dim"
    >
      <i class="pi pi-spin pi-spinner mr-2" /> Renderizando tablatura…
    </div>
    <div v-if="error" class="p-4 text-sm text-red-400">⚠️ alphaTab: {{ error }}</div>

    <div
      v-if="tracks.length > 1"
      class="absolute right-3 top-3 z-20 flex items-center gap-2 rounded-lg border border-stage-600 bg-stage-900/90 px-2.5 py-1.5 backdrop-blur"
    >
      <i class="pi pi-headphones text-xs text-riff-hot" />
      <span class="text-[11px] font-bold text-ink-dim">Instrumento</span>
      <select
        :value="activeTrack"
        class="max-w-52 truncate rounded bg-stage-700 px-2 py-1 text-xs font-semibold text-ink outline-none"
        @change="onSelectTrack"
      >
        <option v-for="t in tracks" :key="t.index" :value="t.index">{{ t.name }}</option>
      </select>
    </div>

    <div ref="scroller" class="h-full w-full overflow-y-auto rounded-xl bg-[#0f0f18]">
      <div ref="host" />
    </div>
  </div>
</template>
