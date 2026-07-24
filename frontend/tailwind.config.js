/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      colors: {
        paper: "#F6F7F5",
        surface: "#FFFFFF",
        ink: "#151E1C",
        muted: "#5B6664",
        line: "#DDE3E1",
        primary: {
          DEFAULT: "#0E5C56",
          soft: "#E4EFEC",
          dark: "#0A423E",
        },
        severity: {
          critical: "#B3261E",
          criticalSoft: "#FBEAE9",
          major: "#B7791F",
          majorSoft: "#FBF1DF",
          minor: "#5B7B95",
          minorSoft: "#EAF0F4",
        },
        status: {
          pending: "#A9720C",
          pendingSoft: "#FBF1DF",
          investigation: "#1D5B8C",
          investigationSoft: "#E8F1F8",
          capa: "#6B4C9A",
          capaSoft: "#F1ECF8",
          closed: "#3E6B4A",
          closedSoft: "#EAF3EC",
        },
      },
      borderRadius: {
        xl2: "1rem",
      },
      boxShadow: {
        card: "0 1px 2px rgba(21,30,28,0.04), 0 1px 12px rgba(21,30,28,0.04)",
      },
    },
  },
  plugins: [],
};
