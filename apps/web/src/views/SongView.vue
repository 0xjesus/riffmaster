<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import { api, waitForJob } from '../api'
import { loadTabStructure, type ParsedTab } from '../lib/structure'
import type { Song, SongMap } from '../types'
import { useSongsStore } from '../stores/songs'
import StudyPanel from './panels/StudyPanel.vue'
import TeleprompterPanel from './panels/TeleprompterPanel.vue'
import PracticePanel from './panels/PracticePanel.vue'

const route = useRoute()
const toast = useToast()
const store = useSongsStore()
const songId = route.params.id as string

const song = ref<Song | null>(null)
const map = ref<SongMap | null>(null)
const parsed = ref<ParsedTab | null>(null)
const mode = ref<'study' | 'teleprompter' | 'practice'>('study')
const analyzing = ref(false)
const busyJob = ref('')

const hasTab = computed(() => song.value?.assets.includes('tab') ?? false)
const extras = computed(() => store.health?.extras)

onMounted(async () => {
  store.loadHealth()
  song.value = await api.getSong(songId)
  if (song.value.has_map) map.value = await api.getMap(songId).catch(() => null)
  if (hasTab.value) parsed.value = await loadTabStructure(songId)
})

async function onUploadTab(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  try {
    await api.uploadTab(songId, file)
    song.value = await api.getSong(songId)
    parsed.value = await loadTabStructure(songId)
    toast.add({ severity: 'success', summary: 'Tab importada 🎼', life: 3000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'No se pudo importar', detail: String(e), life: 6000 })
  }
}

async function analyze() {
  analyzing.value = true
  try {
    map.value = await api.analyze(songId, parsed.value?.structure ?? null)
    toast.add({ severity: 'success', summary: '✨ Mapa de la canción generado', life: 3000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'La IA falló', detail: String(e), life: 8000 })
  } finally {
    analyzing.value = false
  }
}

async function runJob(kind: 'stems' | 'transcribe') {
  try {
    const { job_id } = kind === 'stems' ? await api.makeStems(songId) : await api.makeTranscription(songId)
    busyJob.value = kind
    const job = await waitForJob(job_id, undefined, 3000)
    busyJob.value = ''
    if (job.status === 'error') throw new Error(job.message)
    song.value = await api.getSong(songId)
    toast.add({ severity: 'success', summary: kind === 'stems' ? 'Pistas separadas 🎛️' : 'Transcripción lista 🎼', life: 4000 })
  } catch (e) {
    busyJob.value = ''
    toast.add({ severity: 'error', summary: 'Job falló', detail: String(e), life: 8000 })
  }
}

const modes = [
  { key: 'study' as const, icon: 'pi-book', label: 'Estudiar' },
  { key: 'teleprompter' as const, icon: 'pi-play-circle', label: 'Teleprompter' },
  { key: 'practice' as const, icon: 'pi-refresh', label: 'Práctica' },
]
</script>

<template>
  <div v-if="song" class="flex h-screen flex-col p-6">
    <header class="mb-4 flex flex-wrap items-center gap-4">
      <RouterLink to="/" class="text-ink-dim hover:text-ink"><i class="pi pi-arrow-left" /></RouterLink>
      <div class="min-w-0">
        <div class="flex items-center gap-2">
          <h1 class="truncate text-2xl font-black tracking-tight">{{ song.title }}</h1>
          <span
            v-if="parsed?.keyRoot"
            class="shrink-0 rounded-lg bg-riff/20 px-2 py-0.5 text-sm font-black text-riff-hot ring-1 ring-riff/40"
            :title="parsed.tuningName || 'Tono base (cuerda más grave)'"
          >
            🎸 {{ parsed.keyRoot }}
          </span>
        </div>
        <p class="truncate text-sm text-ink-dim">
          {{ song.artist }}
          <span v-if="parsed?.tuningName" class="ml-1 text-ink-dim/70">· {{ parsed.tuningName }}</span>
        </p>
      </div>

      <div class="ml-auto flex flex-wrap items-center gap-2">
        <label
          class="cursor-pointer rounded-lg border border-stage-600 px-3 py-2 text-xs font-semibold text-ink-dim transition hover:border-riff hover:text-ink"
        >
          <i class="pi pi-upload mr-1" /> {{ hasTab ? 'Reemplazar tab' : 'Importar tab (.gp5)' }}
          <input type="file" accept=".gp,.gpx,.gp5,.gp4,.gp3" class="hidden" @change="onUploadTab" />
        </label>
        <Button
          v-if="extras?.demucs && song.assets.includes('audio') && !song.assets.includes('stem_guitar')"
          size="small"
          severity="secondary"
          :loading="busyJob === 'stems'"
          label="Separar pistas"
          icon="pi pi-sliders-h"
          @click="runJob('stems')"
        />
        <Button
          size="small"
          :label="map ? 'Regenerar mapa IA' : 'Generar mapa IA'"
          icon="pi pi-sparkles"
          class="!bg-ai/15 !text-ai !border-ai/40 ai-glow"
          :loading="analyzing"
          @click="analyze"
        />
      </div>
    </header>

    <nav class="mb-4 flex gap-1 rounded-xl bg-stage-800 p-1">
      <button
        v-for="m in modes"
        :key="m.key"
        class="flex-1 rounded-lg px-4 py-2.5 text-sm font-bold transition"
        :class="mode === m.key ? 'bg-stage-600 text-ink riff-glow' : 'text-ink-dim hover:text-ink'"
        @click="mode = m.key"
      >
        <i :class="`pi ${m.icon} mr-2`" />{{ m.label }}
      </button>
    </nav>

    <div class="min-h-0 flex-1">
      <StudyPanel
        v-if="mode === 'study'"
        :song="song"
        :map="map"
        :analyzing="analyzing"
        :has-tab="hasTab"
        @analyze="analyze"
      />
      <TeleprompterPanel v-else-if="mode === 'teleprompter'" :song="song" :map="map" :parsed="parsed" />
      <PracticePanel v-else :song="song" :map="map" :parsed="parsed" />
    </div>
  </div>
</template>
