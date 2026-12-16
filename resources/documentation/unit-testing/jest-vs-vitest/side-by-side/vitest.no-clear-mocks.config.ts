// Used by clearMocks probes as a positive control: disabling Vitest 5's default
// clearMocks restores Jest-like mock history persistence.
import { resolve } from 'node:path';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    globals: true,
    clearMocks: false,
    include: ['migration-probes/clear-mocks-*.test.js'],
  },
  resolve: {
    alias: {
      '@': resolve(import.meta.dirname, 'src'),
    },
  },
});
