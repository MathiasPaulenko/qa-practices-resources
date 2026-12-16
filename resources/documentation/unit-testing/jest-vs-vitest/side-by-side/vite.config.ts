// vite.config.ts — Vitest 5.1.2 (requires Vite 6.4+/7/8 and Node 22.12+/24/26)
import { resolve } from 'node:path';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    globals: true,
    exclude: ['migration-probes/**', 'node_modules/**'],
    coverage: {
      provider: 'v8',
    },
  },
  resolve: {
    alias: {
      '@': resolve(import.meta.dirname, 'src'),
    },
  },
});
