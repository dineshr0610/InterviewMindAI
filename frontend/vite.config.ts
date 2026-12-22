import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    rollupOptions: {
      output: {
        // Monaco is deliberately NOT a manual chunk: that makes the entry page preload it. It stays inside the lazy coding route.
        manualChunks(id) {
          if (/node_modules\/(react|react-dom|react-router|react-router-dom|scheduler)\//.test(id)) return 'react-vendor'
        },
      },
    },
  },
  server: {
    port: 3000,
    open: true,
  },
})
