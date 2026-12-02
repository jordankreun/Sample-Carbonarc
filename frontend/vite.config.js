import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // host: true so the server is reachable from outside the container.
  server: { host: true, port: 3000, strictPort: true },
  preview: { host: true, port: 3000, strictPort: true },
  test: { environment: 'jsdom', setupFiles: './src/test/setup.js' },
});
