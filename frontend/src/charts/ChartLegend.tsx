import { chart } from './chartTheme'

/** One legend for both charts. */
export function ChartLegend() {
  return (
    <ul className="chart-legend" aria-label="Chart legend">
      <li>
        <svg width="26" height="10" aria-hidden="true">
          <line x1="0" y1="5" x2="26" y2="5" stroke={chart.signal} strokeWidth="2.5" />
        </svg>
        Fitted, tested range
      </li>
      <li>
        <svg width="26" height="10" aria-hidden="true">
          <line x1="0" y1="5" x2="26" y2="5" stroke={chart.signal} strokeWidth="1.5" strokeDasharray="6 4" />
        </svg>
        Extrapolated
      </li>
      <li>
        <svg width="12" height="12" aria-hidden="true">
          <circle cx="6" cy="6" r="4.5" fill={chart.ink} />
        </svg>
        In fit
      </li>
      <li>
        <svg width="12" height="12" aria-hidden="true">
          <circle cx="6" cy="6" r="4" fill="#fff" stroke={chart.ink} strokeWidth="1.5" />
        </svg>
        Excluded
      </li>
      <li>
        <svg width="12" height="12" aria-hidden="true">
          <circle cx="6" cy="6" r="4" fill="#fff" stroke={chart.signal} strokeWidth="2" />
        </svg>
        AOF / selected
      </li>
    </ul>
  )
}
