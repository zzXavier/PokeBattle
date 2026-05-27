import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig({
  base: "/static/",
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
      "/pokemon-images": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: resolve(__dirname, "../src/static"),
    emptyOutDir: true,
  },
});
