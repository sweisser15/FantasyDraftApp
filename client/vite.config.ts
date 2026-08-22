import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      // Forwards /api/* to the ASP.NET service during local dev so the browser
      // never has to deal with cross-origin requests directly.
      // Adjust the target port to match wherever FantasyFootball.Api is running.
      "/api": {
        target: "http://localhost:5080",
        changeOrigin: true,
      },
    },
  },
});
