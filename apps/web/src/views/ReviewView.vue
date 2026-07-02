<script setup lang="ts">
// Repaso del día: cola de repetición espaciada por sección de canción.
import { computed, onMounted, ref } from 'vue'
import Button from 'primevue/button'
import { api } from '../api'
import type { ReviewEntry } from '../types'

const queue = ref<ReviewEntry[]>([])
const loading = ref(true)
const doneCount = ref(0)

const current = computed(() => queue.value[0] ?? null)
const quizQ = computed(() => current.value?.quiz[0] ?? null)
const picked = ref<string | null>(null)

onMounted(async () => {
  queue.value = await api.reviewToday().catch(() => [])
  loading.value = false
})

const RATINGS = [
  { value: 0, label: 'Fallé 😵', class: 'bg-red-500/20 border-red-500 text-red-300' },
  { value: 1, label: 'Me costó 😅', class: 'bg-orange-500/20 border-orange-500 text-orange-300' },
  { value: 2, label: 'Bien 👍', class: 'bg-green-500/20 border-green-500 text-green-300' },
  { value: 3, label: 'Perfecto 🤘', class: 'bg-riff/20 border-riff text-riff-hot' },
]

async function rate(rating: number) {
  if (!current.value) return
  const item = current.value
  await api.rateSection(item.song_id, item.section_id, rating).catch(() => {})
  queue.value.shift()
  doneCount.value++
  picked.value = null
}

function pickQuiz(option: string) {
  if (picked.value !== null) return
  picked.value = option
}

const sectionName = (id: string) =>
  id.replace(/-/g, ' ').replace(/^\w/, (c) => c.toUpperCase())
</script>

<template>
  <div class="mx-auto max-w-2xl p-8">
    <h1 class="text-3xl font-black tracking-tight">Repaso del día</h1>
    <p class="mb-8 mt-1 text-sm text-ink-dim">
      Repetición espaciada: toca o responde, califícate con honestidad, y el algoritmo agenda el
      siguiente repaso justo antes de que lo olvides.
    </p>

    <div v-if="loading" class="py-20 text-center text-ink-dim">
      <i class="pi pi-spin pi-spinner text-2xl" />
    </div>

    <div v-else-if="!current" class="flex flex-col items-center gap-3 rounded-2xl border border-stage-700 bg-stage-800 py-16 text-center">
      <span class="text-5xl">{{ doneCount ? '🏆' : '😎' }}</span>
      <p class="text-xl font-black">
        {{ doneCount ? `¡${doneCount} repasos completados hoy!` : 'Nada pendiente por hoy' }}
      </p>
      <p class="max-w-sm text-sm text-ink-dim">
        {{
          doneCount
            ? 'Tu memoria musical agradece. Vuelve mañana.'
            : 'Genera mapas IA de tus canciones para que sus secciones entren al sistema de repaso.'
        }}
      </p>
      <RouterLink to="/"><Button label="Ir a la biblioteca" text /></RouterLink>
    </div>

    <div v-else class="space-y-5">
      <div class="flex items-center justify-between text-xs text-ink-dim">
        <span>{{ queue.length }} pendientes · {{ doneCount }} hechos</span>
        <span>vence: {{ current.due_date }} · racha de aciertos: {{ current.reps }}</span>
      </div>

      <div class="rounded-2xl border border-stage-700 bg-stage-800 p-6">
        <p class="text-xs font-bold uppercase tracking-widest text-ink-dim">
          {{ current.artist }} — {{ current.title }}
        </p>
        <h2 class="mb-4 mt-1 text-2xl font-black">🎸 {{ sectionName(current.section_id) }}</h2>

        <div v-if="quizQ" class="mb-5 space-y-2">
          <p class="font-bold">{{ quizQ.question }}</p>
          <div class="grid gap-2 sm:grid-cols-2">
            <button
              v-for="o in quizQ.options"
              :key="o"
              class="rounded-lg border px-4 py-3 text-left text-sm font-semibold transition"
              :class="{
                'border-stage-600 bg-stage-700 hover:border-riff': picked === null,
                'border-green-500 bg-green-500/20': picked !== null && o === quizQ.answer,
                'border-red-500 bg-red-500/20': picked === o && o !== quizQ.answer,
                'opacity-50': picked !== null && picked !== o && o !== quizQ.answer,
              }"
              @click="pickQuiz(o)"
            >
              {{ o }}
            </button>
          </div>
        </div>
        <p v-else class="mb-5 rounded-lg bg-stage-700 px-4 py-3 text-sm">
          Toma la guitarra y toca esta sección de memoria (sin ver la tab 😉). Luego califícate.
        </p>

        <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
          <button
            v-for="r in RATINGS"
            :key="r.value"
            class="rounded-xl border px-3 py-3 text-sm font-black transition hover:brightness-125"
            :class="r.class"
            @click="rate(r.value)"
          >
            {{ r.label }}
          </button>
        </div>
      </div>

      <RouterLink
        :to="`/song/${current.song_id}`"
        class="block text-center text-xs text-riff-hot underline-offset-2 hover:underline"
      >
        Abrir la canción para practicar esta sección →
      </RouterLink>
    </div>
  </div>
</template>
