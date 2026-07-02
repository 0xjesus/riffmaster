<script setup lang="ts">
import { onMounted } from 'vue'
import Toast from 'primevue/toast'
import { useSongsStore } from './stores/songs'

const store = useSongsStore()
onMounted(() => store.loadHealth())
</script>

<template>
  <div class="flex min-h-screen bg-stage-950">
    <aside class="flex w-56 shrink-0 flex-col border-r border-stage-700 bg-stage-900 p-4">
      <RouterLink to="/" class="mb-8 flex items-center gap-2 text-xl font-black tracking-tight">
        <span class="text-2xl">🎸</span>
        <span>Riff<span class="text-riff">Master</span></span>
      </RouterLink>

      <nav class="flex flex-col gap-1 text-sm">
        <RouterLink
          to="/"
          class="rounded-lg px-3 py-2.5 font-semibold text-ink-dim transition hover:bg-stage-800 hover:text-ink"
          exact-active-class="!bg-stage-700 !text-ink riff-glow"
        >
          <i class="pi pi-list mr-2" /> Biblioteca
        </RouterLink>
        <RouterLink
          to="/review"
          class="rounded-lg px-3 py-2.5 font-semibold text-ink-dim transition hover:bg-stage-800 hover:text-ink"
          active-class="!bg-stage-700 !text-ink riff-glow"
        >
          <i class="pi pi-calendar mr-2" /> Repaso del día
        </RouterLink>
      </nav>

      <div class="mt-auto space-y-2 text-xs text-ink-dim">
        <div v-if="store.health" class="flex items-center gap-2">
          <span
            class="inline-block h-2 w-2 rounded-full"
            :class="store.health.ai_configured ? 'bg-ai ai-glow' : 'bg-red-500'"
          />
          <span v-if="store.health.ai_configured">✨ IA lista</span>
          <span v-else>IA sin configurar (.env)</span>
        </div>
        <div v-else class="flex items-center gap-2">
          <span class="inline-block h-2 w-2 rounded-full bg-yellow-500" />
          API desconectada
        </div>
        <div v-if="store.health" class="truncate" :title="store.health.ai_model">
          {{ store.health.ai_model }}
        </div>
      </div>
    </aside>

    <main class="min-w-0 flex-1">
      <RouterView />
    </main>
    <Toast position="bottom-right" />
  </div>
</template>
