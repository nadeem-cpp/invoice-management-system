import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// `npm run build` writes dist/, which FastAPI serves (app/main.py, FRONTEND_DIST).
// `npm run dev` proxies /api/* to the FastAPI server.
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 3000,
    proxy: {
      "/api": process.env.API_URL || "http://localhost:8000",
    },
  },
});
