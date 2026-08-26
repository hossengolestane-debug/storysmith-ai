import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

const host = "127.0.0.1";

export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    host,
    port: 1420,
    strictPort: true,
  },
  preview: {
    host,
    port: 4173,
  },
});
