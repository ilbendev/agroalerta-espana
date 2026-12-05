import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // El navegador llama a /api en el mismo origen; así no hace falta CORS.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        rewrite: (ruta) => ruta.replace(/^\/api/, ''),
      },
    },
  },
  test: {
    environment: 'jsdom',
  },
})
