/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#f3fbe7",
          100: "#e5f7cd",
          200: "#cdf0a1",
          300: "#ade46c",
          400: "#93d641",
          500: "#7ac026",
          600: "#5e991b",
          700: "#487519",
          800: "#3c5c1b",
          900: "#334e1b",
        },
        surface: {
          DEFAULT: "#0b1220",
          light: "#f6f7f9",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        card: "0 1px 2px rgba(15,23,42,0.06), 0 8px 24px rgba(15,23,42,0.08)",
      },
    },
  },
  plugins: [],
};
