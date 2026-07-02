// Copia el dist completo de alphaTab (scripts para workers, fuente Bravura y
// soundfont) a public/alphatab para servirlo como estático. Corre en postinstall.
// Nota: el plugin de vite de alphaTab 1.8.3 viene roto (dist/vite/ no se publica),
// por eso usamos el fallback de scriptFile + assets estáticos.
import { cpSync, mkdirSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = dirname(dirname(fileURLToPath(import.meta.url)))
const dist = join(root, 'node_modules', '@coderline', 'alphatab', 'dist')
const dest = join(root, 'public', 'alphatab')

mkdirSync(dest, { recursive: true })
cpSync(dist, dest, { recursive: true })
console.log('[riffmaster] dist de alphaTab copiado a public/alphatab')
