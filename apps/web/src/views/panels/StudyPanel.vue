<script setup lang="ts">
// Modo Estudiar: mapa de la canción + mnemotecnias + avisos + quiz.
import { computed, onMounted, ref, watch } from 'vue'
import Button from 'primevue/button'
import { api } from '../../api'
import AiThinking from '../../components/AiThinking.vue'
import SongMapTimeline from '../../components/SongMapTimeline.vue'
import { sectionColor } from '../../lib/colors'
import type { MasteryMap, QuizItem, Song, SongMap, SongSection } from '../../types'

const props = defineProps<{
  song: Song
  map: SongMap | null
  analyzing: boolean
  hasTab: boolean
}>()
defineEmits<{ analyze: [] }>()

const selected = ref<SongSection | null>(null)
const mastery = ref<MasteryMap>({})

async function loadMastery() {
  mastery.value = await api.mastery(props.song.id).catch(() => ({}))
}
onMounted(loadMastery)
watch(() => props.map, loadMastery)

// Sección más floja (para el atajo "practica tu punto débil")
const weakest = computed<SongSection | null>(() => {
  if (!props.map?.sections.length) return null
  return [...props.map.sections].sort(
    (a, b) => (mastery.value[a.id]?.strength ?? 0) - (mastery.value[b.id]?.strength ?? 0),
  )[0]
})

// Quiz
const quizOn = ref(false)
const quizIndex = ref(0)
const picked = ref<string | null>(null)
const score = ref({ right: 0, wrong: 0 })
const currentQ = computed<QuizItem | null>(() => props.map?.quiz[quizIndex.value] ?? null)

function startQuiz() {
  quizOn.value = true
  quizIndex.value = 0
  picked.value = null
  score.value = { right: 0, wrong: 0 }
}

async function pick(option: string) {
  if (!currentQ.value || picked.value !== null) return
  picked.value = option
  const correct = option === currentQ.value.answer
  score.value[correct ? 'right' : 'wrong']++
  if (currentQ.value.sectionId) {
    api.rateSection(props.song.id, currentQ.value.sectionId, correct ? 2 : 0).catch(() => {})
  }
}

function nextQuestion() {
  picked.value = null
  quizIndex.value++
}
</script>

<template>
  <div class="h-full overflow-y-auto pb-10">
    <AiThinking v-if="analyzing" label="Analizando estructura, tiempos y generando mnemotecnias…" />

    <div v-else-if="!map" class="flex flex-col items-center gap-4 py-20 text-center">
      <span class="text-5xl">🧠</span>
      <p class="text-lg font-bold">Esta canción aún no tiene Mapa</p>
      <p class="max-w-md text-sm text-ink-dim">
        {{
          hasTab
            ? 'La tab ya está cargada: la IA puede leer compases, marcadores y cambios de compás reales.'
            : 'Sin tab, la IA usará su conocimiento de la canción (menos preciso). Importa el .gp5 para máxima fidelidad.'
        }}
      </p>
      <Button label="✨ Generar mapa con IA" class="ai-glow" @click="$emit('analyze')" />
    </div>

    <template v-else>
      <section class="mb-6">
        <h2 class="mb-3 text-sm font-black uppercase tracking-widest text-ink-dim">
          Mapa de la canción <span class="ml-1 rounded bg-ai/15 px-1.5 py-0.5 text-[10px] text-ai">✨ AI</span>
        </h2>
        <SongMapTimeline
          :sections="map.sections"
          :current-id="selected?.id"
          :mastery="mastery"
          animate-in
          @select="(s) => (selected = selected?.id === s.id ? null : s)"
        />
        <div class="mt-2 flex items-center gap-4 text-[11px] text-ink-dim">
          <span class="flex items-center gap-1">
            <span class="inline-block h-1.5 w-6 bg-white/80" /> barra = qué tan dominada la tienes
          </span>
          <span>⏰ = toca repasar</span>
        </div>
      </section>

      <section
        v-if="weakest && (mastery[weakest.id]?.strength ?? 0) < 0.6"
        class="mb-6 flex items-center gap-3 rounded-xl border border-riff/40 bg-riff/5 p-4"
      >
        <span class="text-2xl">🎯</span>
        <div class="text-sm">
          <span class="font-bold">Tu punto débil ahora: </span>
          <span class="font-black text-riff-hot">{{ weakest.name }}</span>
          <span class="text-ink-dim">
            — machácala en modo <b>Práctica</b> (ponla en loop) y contéstala en el quiz para subirla.
          </span>
        </div>
      </section>

      <section v-if="map.warnings.length" class="mb-6 rounded-xl border border-yellow-600/40 bg-yellow-500/5 p-4">
        <h3 class="mb-2 text-xs font-black uppercase tracking-widest text-yellow-500">
          ⚠️ Trampas de tiempo
        </h3>
        <ul class="space-y-1 text-sm">
          <li v-for="(w, i) in map.warnings" :key="i">{{ w }}</li>
        </ul>
      </section>

      <section class="mb-6 grid gap-3 md:grid-cols-2">
        <button
          v-for="s in map.sections"
          :key="s.id"
          class="rounded-xl border p-4 text-left transition"
          :class="
            selected?.id === s.id
              ? 'border-riff bg-stage-700 riff-glow'
              : 'border-stage-700 bg-stage-800 hover:border-stage-600'
          "
          @click="selected = selected?.id === s.id ? null : s"
        >
          <div class="mb-1 flex items-center gap-2">
            <span class="h-3 w-3 rounded-full" :style="{ background: sectionColor(s.name).bg }" />
            <span class="font-black">{{ s.name }}</span>
            <span class="text-xs text-ink-dim">
              compás {{ s.startBar }} · {{ s.bars }}c ×{{ s.repeats }} · {{ s.timeSignature }}
            </span>
          </div>
          <p v-if="s.notes" class="mb-2 text-sm text-ink-dim">{{ s.notes }}</p>
          <p class="rounded-lg bg-ai/10 px-3 py-2 text-sm font-semibold text-ai">
            💡 {{ s.mnemonic }}
          </p>
        </button>
      </section>

      <section v-if="map.quiz.length" class="rounded-2xl border border-stage-700 bg-stage-800 p-6">
        <div class="mb-4 flex items-center justify-between">
          <h2 class="text-sm font-black uppercase tracking-widest text-ink-dim">
            Quiz de estructura <span class="ml-1 rounded bg-ai/15 px-1.5 py-0.5 text-[10px] text-ai">✨ AI</span>
          </h2>
          <span v-if="quizOn" class="text-xs text-ink-dim">
            ✅ {{ score.right }} · ❌ {{ score.wrong }}
          </span>
        </div>

        <Button v-if="!quizOn" label="Empezar quiz 🧠" @click="startQuiz" />

        <div v-else-if="currentQ" class="space-y-3">
          <p class="text-lg font-bold">{{ currentQ.question }}</p>
          <div class="grid gap-2 sm:grid-cols-2">
            <button
              v-for="o in currentQ.options"
              :key="o"
              class="rounded-lg border px-4 py-3 text-left font-semibold transition"
              :class="{
                'border-stage-600 bg-stage-700 hover:border-riff': picked === null,
                'border-green-500 bg-green-500/20': picked !== null && o === currentQ.answer,
                'border-red-500 bg-red-500/20': picked === o && o !== currentQ.answer,
                'border-stage-700 opacity-50': picked !== null && picked !== o && o !== currentQ.answer,
              }"
              @click="pick(o)"
            >
              {{ o }}
            </button>
          </div>

          <!-- Explicación tras responder -->
          <Transition name="fade">
            <div
              v-if="picked !== null"
              class="rounded-lg border p-4"
              :class="picked === currentQ.answer
                ? 'border-green-500/50 bg-green-500/10'
                : 'border-red-500/50 bg-red-500/10'"
            >
              <p class="mb-1 text-sm font-black">
                {{ picked === currentQ.answer ? '✅ ¡Correcto!' : `❌ Era: ${currentQ.answer}` }}
              </p>
              <p class="text-sm text-ink">
                {{ currentQ.explanation || 'La respuesta correcta es ' + currentQ.answer + '.' }}
              </p>
            </div>
          </Transition>

          <div class="flex items-center justify-between">
            <p class="text-xs text-ink-dim">Pregunta {{ quizIndex + 1 }} / {{ map.quiz.length }}</p>
            <Button
              v-if="picked !== null"
              :label="quizIndex + 1 < map.quiz.length ? 'Siguiente →' : 'Ver resultado →'"
              size="small"
              @click="nextQuestion"
            />
          </div>
        </div>

        <div v-else class="text-center">
          <p class="mb-2 text-2xl font-black">
            {{ score.wrong === 0 ? '🏆 ¡Perfecto!' : `Resultado: ${score.right}/${map.quiz.length}` }}
          </p>
          <p class="mb-4 text-sm text-ink-dim">Repite el quiz hasta que te salga limpio — así se graba.</p>
          <Button label="Repetir quiz" severity="secondary" @click="startQuiz" />
        </div>
      </section>
    </template>
  </div>
</template>

<style scoped>
.fade-enter-active {
  transition: opacity 0.25s ease, transform 0.25s ease;
}
.fade-enter-from {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
