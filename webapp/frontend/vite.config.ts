import path from 'node:path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The API (`uv run uvicorn webapp.api:app --port 8010`) runs separately. Requests to /api go
// to it, so the browser sees one origin and the API needs no CORS.
const proxy = {
  '/api': {
    target: process.env.PLANNER_API_URL ?? 'http://127.0.0.1:8010',
    changeOrigin: true,
    rewrite: (p: string) => p.replace(/^\/api/, ''),
  },
}

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': path.resolve(import.meta.dirname, './src') } },
  server: { port: 5180, proxy },
  preview: { port: 5180, proxy },
})
