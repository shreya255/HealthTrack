import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The backend's CORS setting only allows this exact origin, so fail loudly
  // instead of silently moving to another port when 5173 is busy.
  server: { port: 5173, strictPort: true },
});
