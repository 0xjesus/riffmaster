<script setup lang="ts">
import { ref } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import ProgressBar from 'primevue/progressbar'
import { api, waitForJob } from '../api'
import { useSongsStore } from '../stores/songs'

const visible = defineModel<boolean>('visible', { required: true })
const store = useSongsStore()

const url = ref('')
const title = ref('')
const artist = ref('')
const downloading = ref(false)
const progress = ref(0)
const errorMsg = ref('')

async function submit() {
  if (!url.value.trim()) return
  errorMsg.value = ''
  downloading.value = true
  progress.value = 0
  try {
    const song = await api.createSong(url.value.trim(), title.value.trim(), artist.value.trim())
    await store.refresh()
    if (song.job_id) {
      const job = await waitForJob(song.job_id, (j) => (progress.value = Math.round(j.progress * 100)))
      if (job.status === 'error') errorMsg.value = `Descarga falló: ${job.message}`
    }
    await store.refresh()
    if (!errorMsg.value) {
      visible.value = false
      url.value = title.value = artist.value = ''
    }
  } catch (e) {
    errorMsg.value = e instanceof Error ? e.message : String(e)
  } finally {
    downloading.value = false
  }
}
</script>

<template>
  <Dialog v-model:visible="visible" modal header="Agregar canción" class="w-[28rem]">
    <div class="flex flex-col gap-3">
      <label class="text-xs font-semibold text-ink-dim">URL de YouTube</label>
      <InputText v-model="url" placeholder="https://www.youtube.com/watch?v=…" autofocus />
      <div class="grid grid-cols-2 gap-3">
        <div class="flex flex-col gap-1">
          <label class="text-xs font-semibold text-ink-dim">Título (opcional)</label>
          <InputText v-model="title" placeholder="Se autodetecta" />
        </div>
        <div class="flex flex-col gap-1">
          <label class="text-xs font-semibold text-ink-dim">Artista (opcional)</label>
          <InputText v-model="artist" placeholder="Se autodetecta" />
        </div>
      </div>

      <ProgressBar v-if="downloading" :value="progress" class="h-2" />
      <p v-if="downloading" class="text-xs text-ink-dim">
        <i class="pi pi-spin pi-spinner mr-1" /> Bajando audio con yt-dlp…
      </p>
      <p v-if="errorMsg" class="text-xs text-red-400">⚠️ {{ errorMsg }}</p>
    </div>
    <template #footer>
      <Button label="Cancelar" text :disabled="downloading" @click="visible = false" />
      <Button label="Agregar 🤘" :loading="downloading" @click="submit" />
    </template>
  </Dialog>
</template>
