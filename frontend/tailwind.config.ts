import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // AMBR brand palette (neutral slate + an "intelligence" accent).
        brand: {
          50: "#eef2ff",
          100: "#e0e7ff",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca",
        },
        surface: {
          DEFAULT: "#0b0f19",
          soft: "#111726",
          border: "#1e2637",
        },
      },
    },
  },
  plugins: [],
};

export default config;
