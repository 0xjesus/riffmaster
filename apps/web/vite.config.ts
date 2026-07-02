import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// El plugin de vite de alphaTab 1.8.3 está roto (no publica dist/vite/):
// servimos su dist desde public/alphatab y usamos core.scriptFile.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
