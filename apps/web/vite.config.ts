import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

// El plugin de vite de alphaTab 1.8.3 está roto (no publica dist/vite/):
// servimos su dist desde public/alphatab y le pasamos las URLs por settings.
// Además hay que EXCLUIR alphaTab del optimizador de deps de vite: si no,
// vite mangla su web worker (alphaTab.worker.mjs) y el render se cuelga.
export default defineConfig({
  plugins: [vue(), tailwindcss()],
  optimizeDeps: {
    exclude: ['@coderline/alphatab'],
  },
  server: {
    // escuchar en IPv4 e IPv6 → funcionan tanto localhost como 127.0.0.1
    host: true,
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
