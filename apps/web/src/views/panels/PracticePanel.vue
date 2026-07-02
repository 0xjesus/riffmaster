<script setup lang="ts">
// Modo Práctica: loop de secciones, velocidad, metrónomo, count-in y jam
// sobre las pistas separadas. Operable con teclado para no soltar la guitarra.
import { computed, onMounted, onUnmounted, ref } from 'vue'
import Button from 'primevue/button'
import Slider from 'primevue/slider'
import Select from 'primevue/select'
import TabViewer from '../../components/TabViewer.vue'
import { assetUrl } from '../../api'
import { buildLiveSections, currentSectionIndex, type LiveSection } from '../../lib/sections'
import type { ParsedTab } from '../../lib/structure'
import type { Song, SongMap } from '../../types'

const props = defineProps<{ song: Song; map: SongMap | null; parsed: ParsedTab | null }>()

const viewer = ref<InstanceType<typeof TabViewer>>()
const playing = ref(false)
const tick = ref(0)
const speed = ref(100)
const metronome = ref(false)
const countIn = ref(true)
const loopSection = ref<LiveSection | null>(null)
const trackIndex = ref(0)

const sections = computed(() => buildLiveSections(props.map, props.parsed))
const currentIdx = computed(() => currentSectionIndex(sections.value, tick.value))
const hasTab = computed(() => props.song.assets.includes('tab'))
const tracks = computed(
  () => props.parsed?.structure.tracks.map((name, i) => ({ name, i })) ?? [],
)

const jamTracks = computed(() =>
  [
    { kind: 'audio', label: '🎵 Original' },
    { kind: 'no_guitar', label: '🎛️ Sin guitarra (tú eres la guitarra)' },
    { kind: 'stem_guitar', label: '🎸 Solo guitarra' },
  ].filter((t) => props.song.assets.includes(t.kind)),
)

function applySpeed(v: number) {
  speed.value = v
  viewer.value?.setSpeed(v / 100)
}
function toggleMetronome() {
  metronome.value = !metronome.value
  viewer.value?.setMetronome(metronome.value)
}
function toggleCountIn() {
  countIn.value = !countIn.value
  viewer.value?.setCountIn(countIn.value)
}
function selectLoop(s: LiveSection) {
  if (loopSection.value?.id === s.id) {
    loopSection.value = null
    viewer.value?.clearLoop()
  } else {
    loopSection.value = s
    viewer.value?.setLoop(s.startBar, s.endBar)
  }
}
function onViewerLoaded() {
  viewer.value?.setCountIn(countIn.value)
  viewer.value?.setSpeed(speed.value / 100)
}
function jumpSection(delta: number) {
  const target = sections.value[currentIdx.value + delta]
  if (target) viewer.value?.seekToBar(target.startBar)
}

function onKey(e: KeyboardEvent) {
  if (e.target instanceof HTMLInputElement) return
  if (e.code === 'Space') {
    e.preventDefault()
    viewer.value?.playPause()
  } else if (e.code === 'ArrowRight') jumpSection(1)
  else if (e.code === 'ArrowLeft') jumpSection(-1)
}
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div v-if="!hasTab" class="flex h-full flex-col items-center justify-center gap-3 text-center">
    <span class="text-5xl">🔁</span>
    <p class="text-lg font-bold">La práctica con loops necesita la tab</p>
    <p class="max-w-md text-sm text-ink-dim">
      Importa el .gp5 arriba. Mientras tanto puedes tocar sobre las pistas de abajo.
    </p>
    <div v-if="jamTracks.length" class="mt-4 w-full max-w-lg space-y-3">
      <div v-for="t in jamTracks" :key="t.kind" class="rounded-xl bg-stage-800 p-3">
        <p class="mb-1 text-left text-xs font-bold text-ink-dim">{{ t.label }}</p>
        <audio controls preload="none" :src="assetUrl(song.id, t.kind)" class="w-full" />
      </div>
    </div>
  </div>

  <div v-else class="flex h-full flex-col gap-3">
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-xl bg-stage-800 px-4 py-3">
      <Button
        :icon="playing ? 'pi pi-pause' : 'pi pi-play'"
        rounded
        class="riff-glow"
        @click="viewer?.playPause()"
      />
      <Button icon="pi pi-stop" text rounded @click="viewer?.stop()" />

      <div class="flex items-center gap-3">
        <span class="text-xs font-bold text-ink-dim">Velocidad</span>
        <Slider :model-value="speed" :min="50" :max="100" :step="5" class="w-36" @update:model-value="applySpeed($event as number)" />
        <span class="w-10 text-sm font-black text-riff-hot">{{ speed }}%</span>
      </div>

      <button
        class="rounded-lg px-3 py-1.5 text-xs font-bold transition"
        :class="metronome ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'"
        @click="toggleMetronome"
      >
        🥁 Metrónomo
      </button>
      <button
        class="rounded-lg px-3 py-1.5 text-xs font-bold transition"
        :class="countIn ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'"
        @click="toggleCountIn"
      >
        1-2-3-4 Count-in
      </button>

      <Select
        v-if="tracks.length > 1"
        :model-value="trackIndex"
        :options="tracks"
        option-label="name"
        option-value="i"
        size="small"
        class="w-44"
        @update:model-value="(v: number) => { trackIndex = v; viewer?.setTrack(v) }"
      />
    </div>

    <div v-if="sections.length > 1" class="flex flex-wrap gap-1.5">
      <button
        v-for="(s, i) in sections"
        :key="s.id"
        class="rounded-lg border px-3 py-1.5 text-xs font-bold transition"
        :class="[
          loopSection?.id === s.id
            ? 'border-white text-white riff-glow'
            : i === currentIdx
              ? 'border-transparent text-white'
              : 'border-transparent text-white/70 hover:text-white',
        ]"
        :style="{ background: loopSection?.id === s.id || i === currentIdx ? s.color : s.color + '55' }"
        @click="selectLoop(s)"
      >
        <i v-if="loopSection?.id === s.id" class="pi pi-sync mr-1 text-[10px]" />
        {{ s.name }}
      </button>
    </div>

    <div class="min-h-0 flex-1">
      <TabViewer
        ref="viewer"
        :song-id="song.id"
        @loaded="onViewerLoaded"
        @position="(p) => (tick = p.tick)"
        @playing="(v) => (playing = v)"
      />
    </div>

    <details v-if="jamTracks.length" class="rounded-xl bg-stage-800 px-4 py-3">
      <summary class="cursor-pointer text-xs font-bold text-ink-dim">
        🎧 Jam sobre pistas reales ({{ jamTracks.length }})
      </summary>
      <div class="mt-3 grid gap-3 md:grid-cols-2">
        <div v-for="t in jamTracks" :key="t.kind">
          <p class="mb-1 text-xs font-bold text-ink-dim">{{ t.label }}</p>
          <audio controls preload="none" :src="assetUrl(song.id, t.kind)" class="w-full" />
        </div>
      </div>
    </details>

    <p class="text-center text-xs text-ink-dim">
      ESPACIO = tocar/pausar · ←/→ = saltar de sección · clic en una sección = loop infinito
    </p>
  </div>
</template>
