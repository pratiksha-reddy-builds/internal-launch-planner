/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: '#1d2a33',
        muted: '#5b6b75',
        line: '#d5dde2',
        wash: '#f3f6f8',
        agent: { DEFAULT: '#0f6e78', wash: '#e4f2f3' },
        gate: { DEFAULT: '#b26a00', wash: '#fdf1dc' },
        write: { DEFAULT: '#b8452f', wash: '#fbe9e4' },
        ok: { DEFAULT: '#2e7d4f', wash: '#e6f2ea' },
      },
      fontFamily: {
        display: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
        sans: ['"IBM Plex Sans"', 'system-ui', 'sans-serif'],
        mono: ['"IBM Plex Mono"', 'ui-monospace', 'monospace'],
      },
    },
  },
  plugins: [],
}
