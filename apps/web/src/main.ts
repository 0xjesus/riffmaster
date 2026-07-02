import { createApp } from 'vue'
import { createPinia } from 'pinia'
import PrimeVue from 'primevue/config'
import Aura from '@primevue/themes/aura'
import { definePreset } from '@primevue/themes'
import ToastService from 'primevue/toastservice'

import App from './App.vue'
import { router } from './router'
import './style.css'

const RiffPreset = definePreset(Aura, {
  semantic: {
    primary: {
      50: '#f5f3ff',
      100: '#ede9fe',
      200: '#ddd6fe',
      300: '#c4b5fd',
      400: '#a78bfa',
      500: '#8b5cf6',
      600: '#7c3aed',
      700: '#6d28d9',
      800: '#5b21b6',
      900: '#4c1d95',
      950: '#2e1065',
    },
    colorScheme: {
      dark: {
        surface: {
          0: '#ffffff',
          50: '#e8e8f2',
          100: '#c9c9da',
          200: '#9a9ab0',
          300: '#6b6b85',
          400: '#44445c',
          500: '#2a2a3d',
          600: '#1d1d2b',
          700: '#14141f',
          800: '#0d0d15',
          900: '#08080d',
          950: '#050508',
        },
      },
    },
  },
})

createApp(App)
  .use(createPinia())
  .use(router)
  .use(PrimeVue, {
    theme: { preset: RiffPreset, options: { darkModeSelector: '.dark' } },
  })
  .use(ToastService)
  .mount('#app')
