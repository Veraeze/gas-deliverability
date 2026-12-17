// Chart colours and type, matching the CSS variables in styles/global.css.
// Recharts draws SVG from props, so the values are repeated here.
export const chart = {
  ink: '#16181b',
  ink2: '#4a4f57',
  grid: '#e3e5e8',
  signal: '#d4441c',
  sheet: '#ffffff',
  mono: "'IBM Plex Mono', ui-monospace, monospace",
  sans: "'IBM Plex Sans', system-ui, sans-serif",
}

export const axisTick = { fontFamily: chart.mono, fontSize: 11, fill: chart.ink2 }
export const axisLabel = { fontFamily: chart.sans, fontSize: 12, fill: chart.ink }
