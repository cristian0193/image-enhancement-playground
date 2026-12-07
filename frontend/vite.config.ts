import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// El proxy evita CORS en desarrollo: el frontend llama a rutas relativas (/api, /health).
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/health': 'http://127.0.0.1:8000',
    },
  },
})
