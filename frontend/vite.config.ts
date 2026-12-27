import { svelte } from '@sveltejs/vite-plugin-svelte'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [svelte()],
  // Same origin in development and production, so the sign-in cookie and CSP behave the same.
  server: { port: 5173, strictPort: true, proxy: { '/api': 'http://localhost:8000' } },
  build: { outDir: '../handydoctor-auth/www', emptyOutDir: true, target: 'es2022' },
})
