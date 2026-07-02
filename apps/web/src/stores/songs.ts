import { defineStore } from 'pinia'
import { api } from '../api'
import type { Health, Song } from '../types'

export const useSongsStore = defineStore('songs', {
  state: () => ({
    songs: [] as Song[],
    health: null as Health | null,
    loading: false,
  }),
  actions: {
    async refresh() {
      this.loading = true
      try {
        this.songs = await api.listSongs()
      } finally {
        this.loading = false
      }
    },
    async loadHealth() {
      try {
        this.health = await api.health()
      } catch {
        this.health = null
      }
    },
  },
})
