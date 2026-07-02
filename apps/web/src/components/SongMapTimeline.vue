<script setup lang="ts">
// Mapa de la Canción: timeline horizontal de bloques, uno por sección.
// El ancho de cada bloque es proporcional a compases × repeticiones.
import { computed, onMounted, ref } from 'vue'
import gsap from 'gsap'
import type { SongSection } from '../types'

const props = defineProps<{
  sections: SongSection[]
  currentId?: string | null
  animateIn?: boolean
}>()
const emit = defineEmits<{ select: [section: SongSection] }>()

const root = ref<HTMLElement>()
const totalBars = computed(() =>
  props.sections.reduce((acc, s) => acc + s.bars * Math.max(1, s.repeats), 0),
)
const widthPct = (s: SongSection) =>
  (100 * s.bars * Math.max(1, s.repeats)) / Math.max(1, totalBars.value)

onMounted(() => {
  if (props.animateIn && root.value) {
    gsap.from(root.value.querySelectorAll('.map-block'), {
      scaleX: 0,
      transformOrigin: 'left center',
      duration: 0.5,
      ease: 'power2.out',
      stagger: 0.12,
    })
  }
})
</script>

<template>
  <div ref="root" class="w-full">
    <div class="flex h-16 w-full gap-0.5 overflow-hidden rounded-xl">
      <button
        v-for="s in sections"
        :key="s.id"
        class="map-block group relative h-full min-w-6 cursor-pointer transition-all duration-200"
        :style="{ width: widthPct(s) + '%', background: s.color }"
        :class="currentId === s.id ? 'ring-2 ring-white brightness-125 riff-glow' : 'hover:brightness-125'"
        :title="`${s.name} — ${s.bars} compases × ${s.repeats} (${s.timeSignature})`"
        @click="emit('select', s)"
      >
        <span
          class="absolute inset-0 flex items-center justify-center overflow-hidden px-1 text-[11px] font-bold text-white/90 drop-shadow"
        >
          {{ s.name }}
        </span>
        <span
          v-if="s.repeats > 1"
          class="absolute right-1 top-0.5 rounded bg-black/40 px-1 text-[10px] font-black text-white"
        >
          ×{{ s.repeats }}
        </span>
      </button>
    </div>
    <div class="mt-1 flex w-full gap-0.5">
      <div
        v-for="s in sections"
        :key="s.id + '-bars'"
        class="truncate text-center text-[10px] text-ink-dim"
        :style="{ width: widthPct(s) + '%' }"
      >
        {{ s.bars * Math.max(1, s.repeats) }}c · {{ s.timeSignature }}
      </div>
    </div>
  </div>
</template>
