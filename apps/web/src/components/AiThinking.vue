<script setup lang="ts">
// Animación "la IA está pensando": orbe con anillos orbitando + partículas.
import { onMounted, onUnmounted, ref } from 'vue'
import gsap from 'gsap'

defineProps<{ label?: string }>()

const root = ref<HTMLElement>()
let ctx: gsap.Context | undefined

onMounted(() => {
  ctx = gsap.context(() => {
    gsap.to('.ai-ring', {
      rotation: 360,
      duration: 3,
      repeat: -1,
      ease: 'none',
      stagger: { each: 0.4 },
    })
    gsap.to('.ai-core', {
      scale: 1.25,
      duration: 0.9,
      repeat: -1,
      yoyo: true,
      ease: 'sine.inOut',
    })
    gsap.to('.ai-particle', {
      y: -46,
      opacity: 0,
      duration: 1.6,
      repeat: -1,
      ease: 'power1.out',
      stagger: { each: 0.25, repeat: -1 },
    })
  }, root.value)
})
onUnmounted(() => ctx?.revert())
</script>

<template>
  <div ref="root" class="flex flex-col items-center gap-5 py-10">
    <div class="relative h-24 w-24">
      <div
        v-for="i in 3"
        :key="i"
        class="ai-ring absolute inset-0 rounded-full border border-ai/40"
        :style="{ transform: `scale(${1 - i * 0.18})`, borderStyle: i === 2 ? 'dashed' : 'solid' }"
      />
      <div class="ai-core absolute inset-1/3 rounded-full bg-ai/80 ai-glow" />
      <span
        v-for="i in 5"
        :key="'p' + i"
        class="ai-particle absolute bottom-2 h-1.5 w-1.5 rounded-full bg-ai"
        :style="{ left: `${15 + i * 15}%` }"
      />
    </div>
    <p class="animate-pulse text-sm font-semibold tracking-wide text-ai">
      ✨ {{ label ?? 'La IA está analizando…' }}
    </p>
  </div>
</template>
