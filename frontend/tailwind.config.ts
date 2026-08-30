import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: {
          bg: "#0a0b0f",
          panel: "#12141a",
          panel2: "#181b23",
          border: "#242832",
          text: "#e6e8ec",
          muted: "#8b93a3",
        },
        accent: {
          DEFAULT: "#ff5d3a",
          soft: "#ff5d3a1a",
          hover: "#ff7a5c",
        },
        signal: {
          violet: "#8b7cff",
          cyan: "#3ad6ff",
          green: "#3ad68f",
          amber: "#ffb03a",
          red: "#ff5d5d",
        },
      },
      fontFamily: {
        sans: [
          "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Inter", "Roboto",
          "Helvetica Neue", "Arial", "sans-serif",
        ],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      boxShadow: {
        card: "0 1px 0 rgba(255,255,255,0.04) inset, 0 8px 24px rgba(0,0,0,0.35)",
        glow: "0 0 0 1px rgba(255,93,58,0.35), 0 0 24px rgba(255,93,58,0.15)",
      },
      borderRadius: {
        xl: "0.875rem",
        "2xl": "1.25rem",
      },
    },
  },
  plugins: [],
};

export default config;
