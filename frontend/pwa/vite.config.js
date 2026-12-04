// vite.config.js
import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  // FastAPI serves the versioned surface at /api/v1. The proxy strips that
  // prefix so the browser stays same-origin and avoids CORS and IPv6 issues.
  const target = env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000'
  const proxy = {
    '/api/v1': {
      target,
      changeOrigin: true,
      rewrite: (path) => path.replace(/^\/api\/v1/, ''),
      configure: (proxyServer) => {
        proxyServer.on('proxyReq', (_proxyReq, req) => {
          console.info(`[api proxy] ${req.method} ${req.url} -> ${target}`)
        })
        proxyServer.on('error', (error, req) => {
          console.error(`[api proxy error] ${req.method} ${req.url} -> ${target}: ${error.message}`)
        })
      },
    },
  }

  return {
    plugins: [
      react(),
      tailwindcss(),
    ],
    server: { proxy },
    preview: { proxy },
  }
})
