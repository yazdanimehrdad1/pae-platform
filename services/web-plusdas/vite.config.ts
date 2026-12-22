/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react-swc";
import path from "path";

// https://vitejs.dev/config/
export default defineConfig({
  server: {
    host: "::",
    // `make run` passes --port (RUN_PORT, default 5174); the container owns 5173.
    port: 5174,
    proxy: {
      // Same origin in dev as in the container: the browser calls /api on this server, which
      // forwards it to the dev stack's nginx (the container on 5173), not to backend-ot itself:
      // backend-ot wants an access token, and nginx's login check turns the session cookie into
      // one. See docs/same-origin.md.
      '/api': {
        target: process.env.WEB_PLUSDAS_DEV_API_TARGET ?? 'http://localhost:5173',
        changeOrigin: true,
        // Follow backend slash-redirects server-side so they never reach the
        // browser as a cross-origin request. Dev only — see docs/same-origin.md.
        followRedirects: true,
      },
      // The powerflow simulator (Simulation page): /powerflow-api/x -> powerflow's /api/x.
      '/powerflow-api': {
        target: process.env.WEB_PLUSDAS_DEV_POWERFLOW_TARGET ?? 'http://localhost:8020',
        changeOrigin: true,
        rewrite: (requestPath) => requestPath.replace(/^\/powerflow-api/, '/api'),
      },
      // intelli-gateway (the PV forecast): /intelli-gateway-api/x -> its /api/x.
      '/intelli-gateway-api': {
        target: process.env.WEB_PLUSDAS_DEV_INTELLI_GATEWAY_TARGET ?? 'http://localhost:8030',
        changeOrigin: true,
        rewrite: (requestPath) => requestPath.replace(/^\/intelli-gateway-api/, '/api'),
      },
      // The optimizer (Sizing page) through the dev stack's nginx, like /api: it adds the user's
      // access token, which the optimizer passes on to backend-ot.
      '/optimizer-api': {
        target: process.env.WEB_PLUSDAS_DEV_OPTIMIZER_TARGET ?? 'http://localhost:5173',
        changeOrigin: true,
      },
    },
  },
  plugins: [
    react(),
  ],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
      // Types generated from backend-ot's contract (scripts/api-types.mjs). The one import
      // path for API types; on extraction it can point at a published contracts package.
      "@contracts/backend-ot": path.resolve(__dirname, "./src/api/generated/backend-ot.ts"),
      "@contracts/powerflow": path.resolve(__dirname, "./src/api/generated/powerflow.ts"),
      "@contracts/intelli-gateway": path.resolve(__dirname, "./src/api/generated/intelli-gateway.ts"),
      "@contracts/optimizer": path.resolve(__dirname, "./src/api/generated/optimizer.ts"),
    },
  },
  // Unit tests (`make test`): tests/ mirrors src/ (tests/api/sld.test.ts tests src/api/sld.ts) and
  // imports the code through "@/". Node by default (fast); a test that needs a DOM starts with
  // `// @vitest-environment jsdom`.
  test: {
    environment: "node",
    include: ["tests/**/*.test.{ts,tsx}"],
    setupFiles: ["tests/setup.ts"],
    restoreMocks: true,
    unstubGlobals: true,
  },
});
