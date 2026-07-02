<script setup lang="ts">
// Modo Teleprompter: manos libres. La tab corre con cursor y un anunciador
// gigante avisa la siguiente sección con cuenta regresiva en beats.
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import gsap from 'gsap'
import Button from 'primevue/button'
import TabViewer from '../../components/TabViewer.vue'
import { buildLiveSections, currentSectionIndex, type LiveSection } from '../../lib/sections'
import type { ParsedTab } from '../../lib/structure'
import type { Song, SongMap } from '../../types'

const props = defineProps<{ song: Song; map: SongMap | null; parsed: ParsedTab | null }>()

const QUARTER_TICKS = 960
const root = ref<HTMLElement>()
const viewer = ref<InstanceType<typeof TabViewer>>()
const playing = ref(false)
const tick = ref(0)
const transpose = ref(0)
const moveFrets = ref(false)
const announcer = ref<HTMLElement>()

function changeTranspose(delta: number) {
  transpose.value = Math.max(-6, Math.min(6, transpose.value + delta))
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
}
function toggleMoveFrets() {
  moveFrets.value = !moveFrets.value
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
}

const sections = computed<LiveSection[]>(() => buildLiveSections(props.map, props.parsed))
const currentIdx = computed(() => currentSectionIndex(sections.value, tick.value))
const current = computed(() => sections.value[currentIdx.value] ?? null)
const next = computed(() => sections.value[currentIdx.value + 1] ?? null)

const beatsToNext = computed(() => {
  if (!next.value) return Infinity
  return (next.value.startTick - tick.value) / QUARTER_TICKS
})
const countdown = computed(() => {
  const b = Math.ceil(beatsToNext.value)
  return b >= 1 && b <= 4 ? b : null
})

watch(countdown, (val) => {
  if (val !== null && announcer.value) {
    gsap.fromTo(
      announcer.value,
      { scale: 1.6, opacity: 0.4 },
      { scale: 1, opacity: 1, duration: 0.25, ease: 'power3.out' },
    )
  }
})

const hasTab = computed(() => props.song.assets.includes('tab'))

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen()
  else root.value?.requestFullscreen()
}

function onKey(e: KeyboardEvent) {
  if (e.code === 'Space') {
    e.preventDefault()
    viewer.value?.playPause()
  }
}
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div v-if="!hasTab" class="flex h-full flex-col items-center justify-center gap-3 text-center">
    <span class="text-5xl">🎬</span>
    <p class="text-lg font-bold">El teleprompter necesita la tab</p>
    <p class="max-w-md text-sm text-ink-dim">
      Importa el archivo Guitar Pro arriba y esta pantalla tocará la canción con cursor y avisos
      de sección en tiempo real.
    </p>
  </div>

  <div v-else ref="root" class="flex h-full flex-col gap-3 bg-stage-950">
    <div class="flex items-center gap-3">
      <div class="min-w-0 flex-1">
        <div class="flex h-10 w-full gap-0.5 overflow-hidden rounded-lg">
          <div
            v-for="(s, i) in sections"
            :key="s.id"
            class="relative h-full transition-all"
            :style="{
              width: 100 / Math.max(1, sections.length) + '%',
              background: s.color,
              opacity: i === currentIdx ? 1 : 0.35,
            }"
          >
            <span class="absolute inset-0 flex items-center justify-center truncate px-1 text-[10px] font-black text-white/90">
              {{ s.name }}
            </span>
          </div>
        </div>
      </div>
      <div class="flex items-center gap-1.5">
        <button
          class="h-8 w-8 rounded-lg bg-stage-700 text-lg font-black text-ink transition hover:bg-stage-600"
          title="Bajar medio tono"
          @click="changeTranspose(-1)"
        >−</button>
        <span
          class="w-14 text-center text-xs font-black"
          :class="transpose === 0 ? 'text-ink-dim' : 'text-riff-hot'"
          :title="transpose === 0 ? 'Tono original' : 'Semitonos respecto al original'"
        >
          {{ transpose === 0 ? 'Tono' : (transpose > 0 ? '+' : '') + transpose + ' st' }}
        </span>
        <button
          class="h-8 w-8 rounded-lg bg-stage-700 text-lg font-black text-ink transition hover:bg-stage-600"
          title="Subir medio tono"
          @click="changeTranspose(1)"
        >+</button>
        <button
          class="rounded-lg px-2 py-1 text-[11px] font-bold transition"
          :class="moveFrets ? 'bg-riff text-white' : 'bg-stage-700 text-ink-dim'"
          :title="moveFrets ? 'La tab muestra trastes transpuestos' : 'Solo baja el sonido, pisadas igual'"
          @click="toggleMoveFrets"
        >
          {{ moveFrets ? '🎸 trastes' : '🔇 solo son.' }}
        </button>
      </div>
      <Button
        :icon="playing ? 'pi pi-pause' : 'pi pi-play'"
        rounded
        size="large"
        class="riff-glow"
        @click="viewer?.playPause()"
      />
      <Button icon="pi pi-expand" text rounded @click="toggleFullscreen" />
    </div>

    <div class="pointer-events-none flex h-24 items-center justify-center">
      <div v-if="countdown !== null && next" class="flex items-baseline gap-4">
        <span class="text-2xl font-black uppercase tracking-widest" :style="{ color: next.color }">
          {{ next.name }} en
        </span>
        <span ref="announcer" class="text-7xl font-black text-ink drop-shadow-[0_0_20px_rgba(139,92,246,0.8)]">
          {{ countdown }}
        </span>
      </div>
      <div v-else-if="current" class="text-3xl font-black uppercase tracking-widest opacity-80" :style="{ color: current.color }">
        ▶ {{ current.name }}
      </div>
    </div>

    <div class="min-h-0 flex-1">
      <TabViewer
        ref="viewer"
        :song-id="song.id"
        @position="(p) => (tick = p.tick)"
        @playing="(v) => (playing = v)"
      />
    </div>
    <p class="text-center text-xs text-ink-dim">ESPACIO = tocar/pausar · pantalla completa para el atril 🎸</p>
  </div>
</template>
