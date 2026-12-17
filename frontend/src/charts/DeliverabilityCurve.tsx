import { CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Scatter, XAxis, YAxis } from 'recharts'
import type { AnalysisResponse } from '../types/api'
import { compactNumber, deliverabilitySeries } from './chartData'
import { axisLabel, axisTick, chart } from './chartTheme'
import { MarkerShape, MeasuredPointShape } from './PointShape'

interface Props {
  result: AnalysisResponse
  selected?: { q: number; pwf: number } | null
}

/** IPR layout: flowing pressure on the vertical axis, rate on the horizontal. */
export function DeliverabilityCurve({ result, selected }: Props) {
  const s = deliverabilitySeries(result)
  const maxRate = Math.max(...s.measured.map((p) => p.q), s.aof?.q ?? 0)

  return (
    <figure className="chart" aria-label="Deliverability curve: flowing bottom-hole pressure against gas rate">
      <ResponsiveContainer width="100%" height={300} initialDimension={{ width: 520, height: 300 }}>
        <ComposedChart margin={{ top: 10, right: 16, bottom: 26, left: 14 }}>
          <CartesianGrid stroke={chart.grid} />
          <XAxis
            type="number"
            dataKey="q"
            domain={[0, Math.ceil((maxRate * 1.05) / 1000) * 1000]}
            tick={axisTick}
            tickFormatter={compactNumber}
            stroke={chart.ink}
            label={{ ...axisLabel, value: 'Gas rate, q (Mscf/d)', position: 'bottom', offset: 8 }}
          />
          <YAxis
            type="number"
            dataKey="y"
            domain={[0, s.reservoirPressure]}
            allowDataOverflow
            tick={axisTick}
            tickFormatter={compactNumber}
            stroke={chart.ink}
            width={52}
            label={{ ...axisLabel, value: 'Flowing BHP, Pwf (psia)', angle: -90, position: 'insideLeft', offset: -2, style: { textAnchor: 'middle' } }}
          />
          <ReferenceLine y={s.reservoirPressure} stroke={chart.ink2} strokeDasharray="2 3" />
          <Line data={s.extrapolatedLow} dataKey="y" stroke={chart.signal} strokeWidth={1.5} strokeDasharray="6 4" dot={false} isAnimationActive={false} name="Extrapolated" />
          <Line data={s.extrapolatedHigh} dataKey="y" stroke={chart.signal} strokeWidth={1.5} strokeDasharray="6 4" dot={false} isAnimationActive={false} name="Extrapolated above" />
          <Line data={s.tested} dataKey="y" stroke={chart.signal} strokeWidth={2.5} dot={false} isAnimationActive={false} name="Fitted" />
          {s.aof && <Scatter data={[s.aof]} shape={MarkerShape} isAnimationActive={false} name="AOF" />}
          {selected && (
            <>
              <ReferenceLine y={selected.pwf} stroke={chart.signal} strokeDasharray="2 3" />
              <Scatter data={[{ q: selected.q, y: selected.pwf }]} shape={MarkerShape} isAnimationActive={false} name="Selected" />
            </>
          )}
          <Scatter data={s.measured} shape={MeasuredPointShape} isAnimationActive={false} name="Measured" />
        </ComposedChart>
      </ResponsiveContainer>
    </figure>
  )
}
