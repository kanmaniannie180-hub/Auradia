import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const proxy = {
  "/api": { target: "http://localhost:8000", rewrite: (p: string) => p.replace(/^\/api/, "") },
};

export default defineConfig({ plugins: [react()], server: { proxy }, preview: { proxy } });
