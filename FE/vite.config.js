import { fileURLToPath, URL } from 'node:url';

import vue from '@vitejs/plugin-vue';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./resources/js', import.meta.url)),
    },
  },
  server: {
    host: '127.0.0.1',
    port: 8001,
    strictPort: true,
  },
  preview: {
    host: '127.0.0.1',
    port: 8001,
    strictPort: true,
  },
  publicDir: 'public',
});
