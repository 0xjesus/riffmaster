import { createRouter, createWebHistory } from 'vue-router'

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'library', component: () => import('./views/LibraryView.vue') },
    { path: '/song/:id', name: 'song', component: () => import('./views/SongView.vue') },
    { path: '/review', name: 'review', component: () => import('./views/ReviewView.vue') },
  ],
})
