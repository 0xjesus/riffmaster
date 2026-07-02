<script setup lang="ts">
// Vista unificada "Tocar": teleprompter (cursor, mapa con sección activa,
// anunciador) + práctica (loops, velocidad, tono, count-in, cadena, presets)
// en una sola pantalla cómoda.
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import gsap from 'gsap'
import Button from 'primevue/button'
import Slider from 'primevue/slider'
import { useToast } from 'primevue/usetoast'
import TabViewer from '../../components/TabViewer.vue'
import SongMapTimeline from '../../components/SongMapTimeline.vue'
import { api, assetUrl } from '../../api'
import { buildLiveSections, currentSectionIndex, type LiveSection } from '../../lib/sections'
import { sectionColor } from '../../lib/colors'
import type { ParsedTab } from '../../lib/structure'
import type { MasteryMap, PracticePreset, Song, SongMap, TuningInfo } from '../../types'

const props = defineProps<{ song: Song; map: SongMap | null; parsed: ParsedTab | null }>()

const QUARTER_TICKS = 960
const toast = useToast()
const root = ref<HTMLElement>()
const viewer = ref<InstanceType<typeof TabViewer>>()

// estado de reproducción / controles
const playing = ref(false)
const tick = ref(0)
const speed = ref(100)
const metronome = ref(false)
const countIn = ref(true)
const transpose = ref(0)
const moveFrets = ref(false)
const tuning = ref<TuningInfo>({ name: '', notes: [] })
const trackList = ref<{ index: number; name: string }[]>([])
const activeTrack = ref(0)
const loopSection = ref<LiveSection | null>(null)
const mastery = ref<MasteryMap>({})
const presets = ref<PracticePreset[]>([])

// cadena
const chainOn = ref(false)
const chainLen = ref(1)

const hasTab = computed(() => props.song.assets.includes('tab'))
const sections = computed<LiveSection[]>(() => buildLiveSections(props.map, props.parsed))
const currentIdx = computed(() => currentSectionIndex(sections.value, tick.value))
const current = computed(() => sections.value[currentIdx.value] ?? null)
const next = computed(() => sections.value[currentIdx.value + 1] ?? null)
const chainDone = computed(() => chainLen.value >= sections.value.length)

// mapa: usa el SongMap si existe (con nombres/colores), si no las secciones vivas
const mapSections = computed(
  () =>
    props.map?.sections ??
    sections.value.map((s) => ({
      id: s.id,
      name: s.name,
      color: s.color,
      startBar: s.startBar,
      bars: s.endBar - s.startBar + 1,
      repeats: 1,
      timeSignature: '',
      notes: '',
      mnemonic: '',
    })),
)
const currentMapId = computed(() => mapSections.value[currentIdx.value]?.id ?? null)

const NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
function shiftNote(note: string, by: number): string {
  const base = note.replace(/[0-9]/g, '')
  const i = NOTES.indexOf(base)
  return i < 0 ? note : NOTES[(((i + by) % 12) + 12) % 12]
}
const currentNotes = computed(() => tuning.value.notes.map((n) => shiftNote(n, transpose.value)))

// anunciador (cuenta regresiva a la siguiente sección)
const announcer = ref<HTMLElement>()
const beatsToNext = computed(() =>
  next.value ? (next.value.startTick - tick.value) / QUARTER_TICKS : Infinity,
)
const countdown = computed(() => {
  const b = Math.ceil(beatsToNext.value)
  return b >= 1 && b <= 4 ? b : null
})
watch(countdown, (val) => {
  if (val !== null && announcer.value) {
    gsap.fromTo(
      announcer.value,
      { scale: 1.5, opacity: 0.4 },
      { scale: 1, opacity: 1, duration: 0.25, ease: 'power3.out' },
    )
  }
})

// ---- controles ----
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
function changeTranspose(delta: number) {
  transpose.value = Math.max(-6, Math.min(6, transpose.value + delta))
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
}
function toggleMoveFrets() {
  moveFrets.value = !moveFrets.value
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
}
function onViewerLoaded() {
  viewer.value?.setCountIn(countIn.value)
  viewer.value?.setSpeed(speed.value / 100)
}
function selectLoop(sectionId: string) {
  const s = sections.value[mapSections.value.findIndex((m) => m.id === sectionId)]
  if (!s) return
  if (loopSection.value?.id === s.id) {
    loopSection.value = null
    viewer.value?.clearLoop()
  } else {
    loopSection.value = s
    viewer.value?.setLoop(s.startBar, s.endBar)
  }
}
function jumpSection(delta: number) {
  const target = sections.value[currentIdx.value + delta]
  if (target) viewer.value?.seekToBar(target.startBar)
}

// ---- cadena ----
function startChain() {
  chainOn.value = true
  chainLen.value = 1
  loopSection.value = null
  applyChain()
}
function stopChain() {
  chainOn.value = false
  viewer.value?.clearLoop()
}
function applyChain() {
  const first = sections.value[0]
  const last = sections.value[chainLen.value - 1]
  if (first && last) viewer.value?.setLoop(first.startBar, last.endBar)
}
function chainNext() {
  if (chainDone.value) return
  chainLen.value++
  applyChain()
}

// ---- presets ----
const saving = ref(false)
const presetName = ref('')
async function loadPresets() {
  presets.value = await api.listPresets(props.song.id).catch(() => [])
}
function beginSave() {
  presetName.value =
    transpose.value === 0
      ? `Original @ ${speed.value}%`
      : `${transpose.value > 0 ? '+' : ''}${transpose.value} st @ ${speed.value}%`
  saving.value = true
}
async function confirmSave() {
  const name = presetName.value.trim()
  if (!name) return
  try {
    const p = await api.createPreset(props.song.id, name, transpose.value, speed.value)
    presets.value.push(p)
    saving.value = false
    toast.add({ severity: 'success', summary: `Preset "${name}" guardado 🎸`, life: 2500 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'No se pudo guardar', detail: String(e), life: 6000 })
  }
}
function applyPreset(p: PracticePreset) {
  transpose.value = p.transpose
  viewer.value?.setTranspose(p.transpose, moveFrets.value)
  applySpeed(p.speed)
}
async function removePreset(p: PracticePreset) {
  await api.deletePreset(p.id).catch(() => {})
  presets.value = presets.value.filter((x) => x.id !== p.id)
}

const jamTracks = computed(() =>
  [
    { kind: 'audio', label: '🎵 Original' },
    { kind: 'no_guitar', label: '🎛️ Sin guitarra' },
    { kind: 'stem_guitar', label: '🎸 Solo guitarra' },
  ].filter((t) => props.song.assets.includes(t.kind)),
)

function toggleFullscreen() {
  if (document.fullscreenElement) document.exitFullscreen()
  else root.value?.requestFullscreen()
}

function onKey(e: KeyboardEvent) {
  if (e.target instanceof HTMLInputElement) return
  if (e.code === 'Space') {
    e.preventDefault()
    viewer.value?.playPause()
  } else if (e.code === 'ArrowRight') jumpSection(1)
  else if (e.code === 'ArrowLeft') jumpSection(-1)
}
onMounted(() => {
  loadPresets()
  api.mastery(props.song.id).then((m) => (mastery.value = m)).catch(() => {})
  window.addEventListener('keydown', onKey)
})
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div v-if="!hasTab" class="flex h-full flex-col items-center justify-center gap-3 text-center">
    <span class="text-5xl">🎬</span>
    <p class="text-lg font-bold">Esta vista necesita la tab</p>
    <p class="max-w-md text-sm text-ink-dim">
      Importa el archivo Guitar Pro arriba (o deja que la app la busque sola) y aquí podrás tocar
      con cursor, loops, cambio de tono y el anunciador de secciones.
    </p>
    <div v-if="jamTracks.length" class="mt-4 w-full max-w-lg space-y-3">
      <div v-for="t in jamTracks" :key="t.kind" class="rounded-xl bg-stage-800 p-3 text-left">
        <p class="mb-1 text-xs font-bold text-ink-dim">{{ t.label }}</p>
        <audio controls preload="none" :src="assetUrl(song.id, t.kind)" class="w-full" />
      </div>
    </div>
  </div>

  <div v-else ref="root" class="flex h-full flex-col gap-3 bg-stage-950">
    <!-- BARRA DE CONTROL -->
    <div class="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl bg-stage-800 px-4 py-2.5">
      <Button
        :icon="playing ? 'pi pi-pause' : 'pi pi-play'"
        rounded
        size="large"
        class="riff-glow"
        @click="viewer?.playPause()"
      />
      <Button icon="pi pi-stop" text rounded @click="viewer?.stop()" />
      <div class="flex items-center gap-1">
        <Button icon="pi pi-step-backward" text rounded size="small" title="Sección anterior (←)" @click="jumpSection(-1)" />
        <Button icon="pi pi-step-forward" text rounded size="small" title="Siguiente sección (→)" @click="jumpSection(1)" />
      </div>

      <div class="flex items-center gap-2">
        <span class="text-xs font-bold text-ink-dim">Vel</span>
        <Slider :model-value="speed" :min="50" :max="100" :step="5" class="w-28" @update:model-value="applySpeed($event as number)" />
        <span class="w-9 text-sm font-black text-riff-hot">{{ speed }}%</span>
      </div>

      <!-- TONO -->
      <div class="flex items-center gap-1.5">
        <span class="text-xs font-bold text-ink-dim">Tono</span>
        <button class="h-7 w-7 rounded-lg bg-stage-600 text-sm font-black text-ink hover:bg-stage-500" title="Bajar ½ tono" @click="changeTranspose(-1)">−</button>
        <span class="w-12 text-center text-xs font-black" :class="transpose === 0 ? 'text-ink-dim' : 'text-riff-hot'">
          {{ transpose === 0 ? '0 st' : (transpose > 0 ? '+' : '') + transpose + ' st' }}
        </span>
        <button class="h-7 w-7 rounded-lg bg-stage-600 text-sm font-black text-ink hover:bg-stage-500" title="Subir ½ tono" @click="changeTranspose(1)">+</button>
        <button
          class="rounded-lg px-2 py-1 text-[11px] font-bold"
          :class="moveFrets ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'"
          :title="moveFrets ? 'La tab muestra los trastes transpuestos' : 'Mismas pisadas, solo baja el sonido (afinar más grave)'"
          @click="toggleMoveFrets"
        >
          {{ moveFrets ? '🎸 trastes' : '🔇 solo sonido' }}
        </button>
      </div>

      <button class="rounded-lg px-2.5 py-1.5 text-xs font-bold" :class="metronome ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'" @click="toggleMetronome">🥁</button>
      <button class="rounded-lg px-2.5 py-1.5 text-xs font-bold" :class="countIn ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'" @click="toggleCountIn">1-2-3-4</button>

      <Button icon="pi pi-expand" text rounded class="ml-auto" title="Pantalla completa" @click="toggleFullscreen" />
    </div>

    <!-- INSTRUMENTO + AFINACIÓN -->
    <div class="flex flex-wrap items-center gap-x-5 gap-y-2 rounded-xl bg-stage-800 px-4 py-2.5 text-xs">
      <div v-if="trackList.length > 1" class="flex flex-wrap items-center gap-1.5">
        <span class="font-bold text-ink-dim"><i class="pi pi-headphones mr-1" />Instrumento</span>
        <button
          v-for="t in trackList"
          :key="t.index"
          class="rounded-lg px-2.5 py-1 font-bold transition"
          :class="activeTrack === t.index ? 'bg-riff text-white riff-glow' : 'bg-stage-600 text-ink-dim hover:text-ink'"
          @click="viewer?.setTrack(t.index)"
        >
          {{ t.name }}
        </button>
      </div>
      <div v-if="tuning.notes.length" class="flex items-center gap-2">
        <span class="font-bold text-ink-dim">Afinación</span>
        <span class="font-black text-ink">{{ currentNotes.join('–') }}</span>
        <span v-if="transpose === 0" class="text-[10px] text-green-400">● original</span>
        <span v-else class="text-[10px] text-riff-hot">● {{ transpose > 0 ? '+' : '' }}{{ transpose }} st</span>
      </div>
    </div>

    <!-- ANUNCIADOR -->
    <div class="pointer-events-none flex h-16 items-center justify-center">
      <div v-if="countdown !== null && next" class="flex items-baseline gap-3">
        <span class="text-xl font-black uppercase tracking-widest" :style="{ color: sectionColor(next.name).bg }">
          {{ next.name }} en
        </span>
        <span ref="announcer" class="text-6xl font-black text-ink drop-shadow-[0_0_20px_rgba(139,92,246,0.8)]">{{ countdown }}</span>
      </div>
      <div v-else-if="current" class="text-2xl font-black uppercase tracking-widest" :style="{ color: sectionColor(current.name).bg }">
        ▶ {{ current.name }}
      </div>
    </div>

    <!-- MAPA (sección activa iluminada, clic para loop) -->
    <div v-if="mapSections.length">
      <SongMapTimeline
        :sections="mapSections"
        :current-id="loopSection ? undefined : currentMapId"
        :mastery="mastery"
        @select="(s) => selectLoop(s.id)"
      />
      <div class="mt-1 flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-ink-dim">
        <span v-if="loopSection" class="font-bold text-riff-hot">
          🔁 Loop: {{ loopSection.name }} · clic de nuevo para quitar
        </span>
        <span v-else>Clic en una sección = loop infinito para machacarla</span>
        <button
          class="ml-auto rounded-lg px-3 py-1 font-black transition"
          :class="chainOn ? 'bg-ai text-stage-950 ai-glow' : 'bg-stage-600 text-ai'"
          @click="chainOn ? stopChain() : startChain()"
        >
          🔗 Modo Cadena {{ chainOn ? 'ON' : '' }}
        </button>
      </div>
    </div>

    <!-- CADENA -->
    <div v-if="chainOn" class="flex flex-wrap items-center gap-3 rounded-xl border border-ai/40 bg-ai/5 p-3">
      <div class="flex-1">
        <p class="text-sm font-black text-ai">
          🔗 De <b>{{ sections[0]?.name }}</b> a <b>{{ sections[chainLen - 1]?.name }}</b>
          <span class="text-ink-dim">({{ chainLen }}/{{ sections.length }})</span>
        </p>
        <p class="text-xs text-ink-dim">Toca la cadena de memoria; cuando salga limpia, agrega la siguiente.</p>
      </div>
      <Button label="↺ Repetir" size="small" severity="secondary" @click="applyChain" />
      <Button v-if="!chainDone" label="✓ +1" size="small" class="!bg-ai !text-stage-950" @click="chainNext" />
      <span v-else class="rounded-lg bg-ai/20 px-3 py-1.5 text-sm font-black text-ai">🏆 ¡Completa!</span>
    </div>

    <!-- PRESETS -->
    <div class="flex flex-wrap items-center gap-1.5 rounded-xl bg-stage-800 px-4 py-2 text-xs">
      <span class="font-bold text-ink-dim">Presets</span>
      <button
        v-for="p in presets"
        :key="p.id"
        class="group flex items-center gap-1 rounded-lg bg-stage-600 px-2.5 py-1 font-bold text-ink hover:bg-riff hover:text-white"
        @click="applyPreset(p)"
      >
        {{ p.name }}
        <i class="pi pi-times ml-0.5 text-[9px] opacity-50 hover:opacity-100" @click.stop="removePreset(p)" />
      </button>
      <template v-if="saving">
        <input v-model="presetName" class="w-40 rounded-lg bg-stage-600 px-2 py-1 font-semibold text-ink outline-none ring-1 ring-riff" placeholder="Nombre" @keyup.enter="confirmSave" @keyup.esc="saving = false" />
        <button class="rounded-lg bg-riff px-2.5 py-1 font-bold text-white" @click="confirmSave">Guardar</button>
        <button class="text-ink-dim hover:text-ink" @click="saving = false">✕</button>
      </template>
      <button v-else class="rounded-lg border border-dashed border-riff/50 px-2.5 py-1 font-bold text-riff-hot hover:bg-riff/10" @click="beginSave">
        <i class="pi pi-plus text-[10px]" /> Guardar tono actual
      </button>
    </div>

    <!-- TAB -->
    <div class="min-h-0 flex-1">
      <TabViewer
        ref="viewer"
        :song-id="song.id"
        @loaded="onViewerLoaded"
        @tuning="(t) => (tuning = t)"
        @tracks="(list, active) => { trackList = list; activeTrack = active }"
        @position="(p) => (tick = p.tick)"
        @playing="(v) => (playing = v)"
      />
    </div>

    <p class="text-center text-xs text-ink-dim">
      ESPACIO = tocar/pausar · ←/→ = saltar sección · clic en sección = loop · ⛶ pantalla completa
    </p>
  </div>
</template>
