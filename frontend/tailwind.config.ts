import type { Config } from "tailwindcss";
import defaultTheme from "tailwindcss/defaultTheme";

// Semantic colors: values live in src/index.css as CSS variables, with one set for
// the light theme (:root) and one for the dark theme (.dark on <html>).
const token = (name: string) => `rgb(var(--c-${name}) / <alpha-value>)`;

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", ...defaultTheme.fontFamily.sans],
        urdu: ['"Noto Nastaliq Urdu"', "serif"],
      },
      colors: {
        canvas: token("canvas"),
        surface: token("surface"),
        raised: token("raised"),
        line: token("line"),
        ink: {
          DEFAULT: token("ink"),
          muted: token("ink-muted"),
          subtle: token("ink-subtle"),
        },
        brand: {
          DEFAULT: token("brand"),
          hover: token("brand-hover"),
          ink: token("brand-ink"),
        },
        success: token("success"),
        warning: token("warning"),
        danger: token("danger"),
      },
    },
  },
  plugins: [],
} satisfies Config;
