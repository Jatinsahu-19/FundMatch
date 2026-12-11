import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    // Bind IPv4 explicitly: on Windows `localhost` resolves to IPv6 ::1 first,
    // while uvicorn listens on 127.0.0.1 — that mismatch caused proxy
    // ECONNREFUSED / browser "Failed to fetch". Open http://127.0.0.1:5173.
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    // Proxy API calls to the FastAPI backend during development.
    // Use 127.0.0.1 (not localhost) so Node never tries IPv6 ::1.
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
})
