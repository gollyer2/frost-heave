import { defineConfig } from 'vite';

// Relative paths, because itch.io serves the game from a folder of its own.
export default defineConfig({
  base: './',
  build: { target: 'es2022', assetsInlineLimit: 0, chunkSizeWarningLimit: 1200 },
});
