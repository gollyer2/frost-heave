import { defineConfig } from 'vite';

// Relative paths, because itch.io serves the game from a folder of its own.
export default defineConfig({
  base: './',
  // Tools, tests and documents are not part of the page: saving one of them must not reload it.
  server: { watch: { ignored: ['**/tools/**', '**/tests/**', '**/docs/**', '**/shots/**', '**/.private/**'] } },
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1200 },
});
