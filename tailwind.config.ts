import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      // Landscape stage: copy beside the building. Portrait, at any width,
      // puts it underneath. Matches the aspect test in townScene.ts.
      // "short" is a phone on its side; it must come last to win.
      screens: {
        stage: { raw: "(min-width: 640px) and (min-aspect-ratio: 1/1)" },
        short: { raw: "(max-height: 500px) and (min-aspect-ratio: 1/1)" },
      },
      // Kaduna at ten in the morning. The page is sky; surfaces are white
      // plaster; the red is the square from the wordmark; earth is the
      // laterite the town (and the footer) stands on.
      //
      // Contrast on page / white: ink 14+, muted 6.8 / 7.8, faint 4.9 / 5.7,
      // signal-hi 5.6 / 6.4. White on signal-deep 5.6, on earth 8.1, on
      // telegram 5.4. Plain signal is for marks only, never for text.
      colors: {
        page: "#eaf3f8",
        cream: "#f7f4ec",
        surface: "#ffffff",
        deep: "#dcebf4",
        line: "#cfdfe9",
        "line-hi": "#a9c0ce",
        ink: "#14242e",
        muted: "#41545f",
        faint: "#566a76",
        signal: "#e4323f",
        "signal-hi": "#bd1e2b",
        "signal-deep": "#c9202d",
        earth: "#7c301f",
        "earth-hi": "#a9452c",
        keke: "#f8be22",
        telegram: "#1a6fb0",
      },
      fontFamily: {
        sans: ["var(--font-archivo)", "system-ui", "sans-serif"],
        soft: ["var(--font-dm)", "system-ui", "sans-serif"],
      },
      // Surfaces and media are square, controls are pills. Nothing between.
      borderRadius: {
        none: "0", DEFAULT: "0", sm: "0", md: "0", lg: "0", xl: "0", "2xl": "0", "3xl": "0", full: "9999px",
      },
      maxWidth: { content: "1240px", wide: "1440px" },
    },
  },
  plugins: [],
};

export default config;
