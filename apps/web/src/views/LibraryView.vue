<script setup lang="ts">
import { onMounted, ref } from 'vue'
import Button from 'primevue/button'
import Tag from 'primevue/tag'
import { useSongsStore } from '../stores/songs'
import AddSongDialog from '../components/AddSongDialog.vue'
import type { Song } from '../types'

const store = useSongsStore()
const showAdd = ref(false)
onMounted(() => store.refresh())

const searchLinks = (s: Song) => [
  {
    label: 'Songsterr',
    url: `https://www.songsterr.com/?pattern=${encodeURIComponent(`${s.artist} ${s.title}`)}`,
  },
  {
    label: 'Google .gp5',
    url: `https://www.google.com/search?q=${encodeURIComponent(`${s.artist} ${s.title} guitar pro tab download`)}`,
  },
]
</script>

<template>
  <div class="p-8">
    <div class="mb-8 flex items-center justify-between">
      <div>
        <h1 class="text-3xl font-black tracking-tight">Biblioteca</h1>
        <p class="mt-1 text-sm text-ink-dim">Tus canciones, listas para dominarse.</p>
      </div>
      <Button label="Agregar canción" icon="pi pi-plus" @click="showAdd = true" />
    </div>

    <div
      v-if="!store.songs.length && !store.loading"
      class="flex flex-col items-center gap-4 rounded-2xl border border-dashed border-stage-600 py-24 text-center"
    >
      <span class="text-5xl">🎸</span>
      <p class="text-lg font-bold">Aún no hay canciones</p>
      <p class="max-w-sm text-sm text-ink-dim">
        Pega una URL de YouTube y RiffMaster baja el audio. Luego súbele su tab Guitar Pro y deja
        que la IA arme tu mapa de memorización.
      </p>
      <Button label="Agregar la primera" icon="pi pi-plus" @click="showAdd = true" />
    </div>

    <div class="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-3">
      <RouterLink
        v-for="s in store.songs"
        :key="s.id"
        :to="`/song/${s.id}`"
        class="group overflow-hidden rounded-2xl border border-stage-700 bg-stage-800 transition hover:-translate-y-0.5 hover:border-riff/60 hover:riff-glow"
      >
        <div class="relative aspect-video overflow-hidden bg-stage-900">
          <img
            v-if="s.thumbnail_url"
            :src="s.thumbnail_url"
            class="h-full w-full object-cover opacity-70 transition group-hover:scale-105 group-hover:opacity-90"
          />
          <div class="absolute inset-0 bg-gradient-to-t from-stage-950 to-transparent" />
          <div class="absolute bottom-2 left-3 right-3">
            <p class="truncate text-lg font-black drop-shadow">{{ s.title }}</p>
            <p class="truncate text-xs text-ink-dim">{{ s.artist }}</p>
          </div>
        </div>
        <div class="flex flex-wrap items-center gap-1.5 p-3">
          <Tag v-if="s.assets.includes('audio')" value="🎵 audio" severity="secondary" />
          <Tag v-if="s.assets.includes('tab')" value="🎼 tab" severity="info" />
          <Tag v-if="s.has_map" value="✨ mapa IA" class="!bg-ai/20 !text-ai" />
          <Tag v-if="s.assets.includes('stem_guitar')" value="🎛️ stems" severity="success" />
          <span v-if="!s.assets.includes('tab')" class="ml-auto flex gap-2 text-[11px]">
            <a
              v-for="l in searchLinks(s)"
              :key="l.label"
              :href="l.url"
              target="_blank"
              class="text-riff-hot underline-offset-2 hover:underline"
              @click.stop
            >
              buscar en {{ l.label }}
            </a>
          </span>
        </div>
      </RouterLink>
    </div>

    <AddSongDialog v-model:visible="showAdd" />
  </div>
</template>
