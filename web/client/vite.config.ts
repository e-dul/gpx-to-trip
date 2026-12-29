import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// `npm run dev` serves the client itself and takes the run from a started server.
const server = "http://127.0.0.1:8710";

export default defineConfig({
  plugins: [react()],
  server: { host: "127.0.0.1", proxy: { "/api": server, "/report": server } },
  test: { environment: "jsdom" },
});
