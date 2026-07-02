<script setup lang="ts">
// Wrapper Vue de alphaTab: carga la tab de la canción, reproduce con cursor,
// permite loop por compases y velocidad. Expone la estructura de la partitura
// (marcadores/compases/tempos) para mandarla a la IA.
import { onMounted, onUnmounted, ref } from 'vue'
import * as alphaTab from '@coderline/alphatab'
import { assetUrl } from '../api'
import type { TabStructure } from '../types'

const props = defineProps<{ songId: string }>()
const emit = defineEmits<{
  loaded: [structure: TabStructure, barStartTicks: number[]]
  noTab: []
  position: [pos: { tick: number; endTick: number; timeMs: number; endTimeMs: number }]
  playing: [isPlaying: boolean]
}>()

const host = ref<HTMLElement>()
const scroller = ref<HTMLElement>()
const ready = ref(false)
const error = ref('')

let api: alphaTab.AlphaTabApi | undefined
let barStartTicks: number[] = []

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

  api.renderFinished.on(() => (ready.value = true))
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
  if (track) api.renderTracks([track])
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
    <div ref="scroller" class="h-full w-full overflow-y-auto rounded-xl bg-[#0f0f18]">
      <div ref="host" />
    </div>
  </div>
</template>
