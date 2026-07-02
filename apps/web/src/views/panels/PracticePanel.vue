<script setup lang="ts">
// Modo Práctica: loop de secciones, velocidad, metrónomo, count-in y jam
// sobre las pistas separadas. Operable con teclado para no soltar la guitarra.
import { computed, onMounted, onUnmounted, ref } from 'vue'
import Button from 'primevue/button'
import Slider from 'primevue/slider'
import { useToast } from 'primevue/usetoast'
import TabViewer from '../../components/TabViewer.vue'
import { api, assetUrl } from '../../api'
import { buildLiveSections, currentSectionIndex, type LiveSection } from '../../lib/sections'
import type { ParsedTab } from '../../lib/structure'
import type { PracticePreset, Song, SongMap, TuningInfo } from '../../types'

const props = defineProps<{ song: Song; map: SongMap | null; parsed: ParsedTab | null }>()

const viewer = ref<InstanceType<typeof TabViewer>>()
const playing = ref(false)
const tick = ref(0)
const speed = ref(100)
const metronome = ref(false)
const countIn = ref(true)
const transpose = ref(0)
const moveFrets = ref(false) // false = solo baja el sonido; true = baja tono y trastes
const tuning = ref<TuningInfo>({ name: '', notes: [] })
const presets = ref<PracticePreset[]>([])
const loopSection = ref<LiveSection | null>(null)

// Afinación mostrada según la transposición actual (grave→agudo)
const NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
function shiftNote(note: string, by: number): string {
  const base = note.replace(/[0-9]/g, '')
  const i = NOTES.indexOf(base)
  if (i < 0) return note
  return NOTES[(((i + by) % 12) + 12) % 12]
}
const currentNotes = computed(() => tuning.value.notes.map((n) => shiftNote(n, transpose.value)))

const toast = useToast()
const saving = ref(false)
const presetName = ref('')

onMounted(loadPresets)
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
    toast.add({
      severity: 'error',
      summary: 'No se pudo guardar el preset',
      detail: String(e),
      life: 6000,
    })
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

// Modo Cadena: aprende sección 1, luego 1→2, luego 1→2→3… (encadenado)
const chainOn = ref(false)
const chainLen = ref(1)

const sections = computed(() => buildLiveSections(props.map, props.parsed))
const currentIdx = computed(() => currentSectionIndex(sections.value, tick.value))
const hasTab = computed(() => props.song.assets.includes('tab'))
const chainDone = computed(() => chainLen.value >= sections.value.length)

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
function chainRepeat() {
  chainLen.value = Math.max(1, chainLen.value - 1)
  applyChain()
}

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
function changeTranspose(delta: number) {
  transpose.value = Math.max(-6, Math.min(6, transpose.value + delta))
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
}
function toggleMoveFrets() {
  moveFrets.value = !moveFrets.value
  viewer.value?.setTranspose(transpose.value, moveFrets.value)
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

      <div class="flex items-center gap-1.5">
        <span class="text-xs font-bold text-ink-dim">Tono</span>
        <button
          class="h-7 w-7 rounded-lg bg-stage-600 text-sm font-black text-ink transition hover:bg-stage-500"
          title="Bajar medio tono"
          @click="changeTranspose(-1)"
        >−</button>
        <span
          class="w-12 text-center text-xs font-black"
          :class="transpose === 0 ? 'text-ink-dim' : 'text-riff-hot'"
        >
          {{ transpose > 0 ? '+' : '' }}{{ transpose }} st
        </span>
        <button
          class="h-7 w-7 rounded-lg bg-stage-600 text-sm font-black text-ink transition hover:bg-stage-500"
          title="Subir medio tono"
          @click="changeTranspose(1)"
        >+</button>
        <button
          v-if="transpose !== 0"
          class="text-xs text-ink-dim underline-offset-2 hover:underline"
          @click="changeTranspose(-transpose)"
        >reset</button>
        <button
          class="rounded-lg px-2 py-1 text-[11px] font-bold transition"
          :class="moveFrets ? 'bg-riff text-white' : 'bg-stage-600 text-ink-dim'"
          :title="moveFrets
            ? 'La tab muestra los trastes transpuestos (bajan las pisadas)'
            : 'Las pisadas se quedan igual, solo baja el sonido (como afinar más grave)'"
          @click="toggleMoveFrets"
        >
          {{ moveFrets ? '🎸 mueve trastes' : '🔇 solo sonido' }}
        </button>
      </div>

      <button
        v-if="sections.length > 1"
        class="ml-auto rounded-lg px-3 py-1.5 text-xs font-black transition"
        :class="chainOn ? 'bg-ai text-stage-950 ai-glow' : 'bg-stage-600 text-ai'"
        @click="chainOn ? stopChain() : startChain()"
      >
        🔗 Modo Cadena {{ chainOn ? 'ON' : '' }}
      </button>
    </div>

    <!-- Afinación + presets de práctica -->
    <div class="flex flex-wrap items-center gap-x-6 gap-y-2 rounded-xl bg-stage-800 px-4 py-2.5 text-xs">
      <div v-if="tuning.notes.length" class="flex items-center gap-2">
        <span class="font-bold text-ink-dim">Afinación</span>
        <span class="font-black text-ink">
          {{ currentNotes.join('–') }}
        </span>
        <span v-if="tuning.name" class="rounded bg-stage-600 px-1.5 py-0.5 text-[10px] text-ink-dim">
          {{ tuning.name }}
        </span>
        <span v-if="transpose === 0" class="text-[10px] text-green-400">● tono original</span>
        <span v-else class="text-[10px] text-riff-hot">
          ● {{ transpose > 0 ? '+' : '' }}{{ transpose }} st vs original
        </span>
      </div>

      <div class="ml-auto flex flex-wrap items-center gap-1.5">
        <span class="font-bold text-ink-dim">Presets</span>
        <button
          v-for="p in presets"
          :key="p.id"
          class="group flex items-center gap-1 rounded-lg bg-stage-600 px-2.5 py-1 font-bold text-ink transition hover:bg-riff hover:text-white"
          @click="applyPreset(p)"
        >
          {{ p.name }}
          <span class="text-[10px] text-ink-dim group-hover:text-white/80">
            ({{ p.transpose > 0 ? '+' : '' }}{{ p.transpose }}st·{{ p.speed }}%)
          </span>
          <i class="pi pi-times ml-0.5 text-[9px] opacity-50 hover:opacity-100" @click.stop="removePreset(p)" />
        </button>
        <template v-if="saving">
          <input
            v-model="presetName"
            class="w-40 rounded-lg bg-stage-600 px-2 py-1 text-xs font-semibold text-ink outline-none ring-1 ring-riff"
            placeholder="Nombre del preset"
            autofocus
            @keyup.enter="confirmSave"
            @keyup.esc="saving = false"
          />
          <button class="rounded-lg bg-riff px-2.5 py-1 font-bold text-white" @click="confirmSave">
            Guardar
          </button>
          <button class="text-ink-dim hover:text-ink" @click="saving = false">✕</button>
        </template>
        <button
          v-else
          class="rounded-lg border border-dashed border-riff/50 px-2.5 py-1 font-bold text-riff-hot transition hover:bg-riff/10"
          @click="beginSave"
        >
          <i class="pi pi-plus text-[10px]" /> Guardar tono actual
        </button>
      </div>
    </div>

    <!-- Panel del Modo Cadena: memoriza el ORDEN encadenando secciones -->
    <div
      v-if="chainOn"
      class="flex flex-wrap items-center gap-3 rounded-xl border border-ai/40 bg-ai/5 p-4"
    >
      <div class="flex-1">
        <p class="text-sm font-black text-ai">
          🔗 Encadenado: tocando de <b>{{ sections[0]?.name }}</b> hasta
          <b>{{ sections[chainLen - 1]?.name }}</b>
          <span class="text-ink-dim">({{ chainLen }}/{{ sections.length }} secciones)</span>
        </p>
        <p class="mt-0.5 text-xs text-ink-dim">
          Toca la cadena completa de memoria en loop. Cuando te salga limpia, agrega la siguiente.
          Así grabas el <b>orden y las transiciones</b>, no solo las partes sueltas.
        </p>
        <div class="mt-2 flex gap-1">
          <span
            v-for="(s, i) in sections"
            :key="s.id"
            class="h-2 flex-1 rounded-full transition"
            :style="{ background: i < chainLen ? s.color : '#2a2a3d' }"
          />
        </div>
      </div>
      <div class="flex gap-2">
        <Button label="↺ Repetir" size="small" severity="secondary" @click="applyChain" />
        <Button v-if="chainLen > 1" icon="pi pi-minus" size="small" severity="secondary" @click="chainRepeat" />
        <Button
          v-if="!chainDone"
          label="✓ Me salió, +1"
          size="small"
          class="!bg-ai !text-stage-950"
          @click="chainNext"
        />
        <span v-else class="rounded-lg bg-ai/20 px-3 py-1.5 text-sm font-black text-ai">🏆 ¡Canción completa!</span>
      </div>
    </div>

    <div v-if="sections.length > 1 && !chainOn" class="flex flex-wrap gap-1.5">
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
        @tuning="(t) => (tuning = t)"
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
