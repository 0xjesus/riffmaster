<script setup lang="ts">
// Árbol de navegación del sidebar: canciones agrupadas por artista.
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useSongsStore } from '../stores/songs'

const store = useSongsStore()
const route = useRoute()

const groups = computed(() => {
  const byArtist = new Map<string, typeof store.songs>()
  for (const s of store.songs) {
    const key = s.artist?.trim() || 'Sin artista'
    if (!byArtist.has(key)) byArtist.set(key, [])
    byArtist.get(key)!.push(s)
  }
  return [...byArtist.entries()]
    .map(([artist, songs]) => ({
      artist,
      songs: [...songs].sort((a, b) => a.title.localeCompare(b.title)),
    }))
    .sort((a, b) => a.artist.localeCompare(b.artist))
})

const collapsed = ref<Set<string>>(new Set())
function toggle(artist: string) {
  const next = new Set(collapsed.value)
  next.has(artist) ? next.delete(artist) : next.add(artist)
  collapsed.value = next
}

const currentSongId = computed(() => (route.name === 'song' ? String(route.params.id) : null))
</script>

<template>
  <div class="min-h-0 flex-1 overflow-y-auto">
    <p class="mb-1 px-3 text-[10px] font-black uppercase tracking-widest text-ink-dim">
      Mis canciones
    </p>

    <p v-if="!store.songs.length" class="px-3 py-2 text-xs text-ink-dim">
      Aún no hay canciones.
    </p>

    <div v-for="g in groups" :key="g.artist" class="mb-0.5">
      <button
        class="flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-left text-xs font-bold text-ink transition hover:bg-stage-800"
        @click="toggle(g.artist)"
      >
        <i
          class="pi text-[10px] text-ink-dim transition-transform"
          :class="collapsed.has(g.artist) ? 'pi-chevron-right' : 'pi-chevron-down'"
        />
        <i class="pi pi-user text-[10px] text-riff-hot" />
        <span class="truncate">{{ g.artist }}</span>
        <span class="ml-auto rounded bg-stage-700 px-1.5 text-[10px] text-ink-dim">{{ g.songs.length }}</span>
      </button>

      <div v-show="!collapsed.has(g.artist)" class="ml-3 border-l border-stage-700 pl-1">
        <RouterLink
          v-for="s in g.songs"
          :key="s.id"
          :to="`/song/${s.id}`"
          class="flex items-center gap-1.5 truncate rounded-md px-2 py-1.5 text-xs transition"
          :class="currentSongId === s.id
            ? 'bg-stage-700 font-bold text-ink riff-glow'
            : 'text-ink-dim hover:bg-stage-800 hover:text-ink'"
        >
          <span class="truncate">{{ s.title }}</span>
          <span class="ml-auto flex shrink-0 gap-0.5 text-[9px]">
            <span v-if="s.assets.includes('tab')" title="tiene tab">🎼</span>
            <span v-if="s.has_map" title="tiene mapa IA">✨</span>
          </span>
        </RouterLink>
      </div>
    </div>
  </div>
</template>
