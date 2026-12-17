import { CartesianGrid, ComposedChart, Line, ReferenceLine, ResponsiveContainer, Scatter, XAxis, YAxis } from 'recharts'
import type { AnalysisResponse } from '../types/api'
import { backPressureSeries, compactNumber, logDomain, logTicks } from './chartData'
import { axisLabel, axisTick, chart } from './chartTheme'
import { MarkerShape, MeasuredPointShape } from './PointShape'

/** Log-log Δp² against rate: the fitted model is a straight line of slope 1/n. */
export function BackPressurePlot({ result }: { result: AnalysisResponse }) {
  const s = backPressureSeries(result)
  const xDomain = logDomain([...s.measured.map((p) => p.q), ...s.extrapolated.map((p) => p.q)])
  const yDomain = logDomain([...s.measured.map((p) => p.y), s.reservoirPressureSquared * 1.01])
  const aof = s.extrapolated.at(-1)

  return (
    <figure className="chart" aria-label="Back-pressure plot: pressure-squared drawdown against gas rate on log-log axes">
      <ResponsiveContainer width="100%" height={300} initialDimension={{ width: 520, height: 300 }}>
        <ComposedChart margin={{ top: 10, right: 16, bottom: 26, left: 14 }}>
          <CartesianGrid stroke={chart.grid} />
          <XAxis
            type="number"
            dataKey="q"
            scale="log"
            domain={xDomain}
            ticks={logTicks(xDomain)}
            allowDataOverflow
            tick={axisTick}
            tickFormatter={compactNumber}
            stroke={chart.ink}
            label={{ ...axisLabel, value: 'Gas rate, q (Mscf/d)', position: 'bottom', offset: 8 }}
          />
          <YAxis
            type="number"
            dataKey="y"
            scale="log"
            domain={yDomain}
            ticks={logTicks(yDomain)}
            allowDataOverflow
            tick={axisTick}
            tickFormatter={compactNumber}
            stroke={chart.ink}
            width={52}
            label={{ ...axisLabel, value: 'P̄r² − Pwf² (psia²)', angle: -90, position: 'insideLeft', offset: -2, style: { textAnchor: 'middle' } }}
          />
          <ReferenceLine
            y={s.reservoirPressureSquared}
            stroke={chart.ink2}
            strokeDasharray="2 3"
            label={{ value: 'P̄r²', position: 'insideTopLeft', fontFamily: chart.sans, fontSize: 11, fill: chart.ink2 }}
          />
          <Line data={s.extrapolated} dataKey="y" stroke={chart.signal} strokeWidth={1.5} strokeDasharray="6 4" dot={false} isAnimationActive={false} />
          <Line data={s.fitted} dataKey="y" stroke={chart.signal} strokeWidth={2.5} dot={false} isAnimationActive={false} />
          {aof && <Scatter data={[aof]} shape={MarkerShape} isAnimationActive={false} />}
          <Scatter data={s.measured} shape={MeasuredPointShape} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </figure>
  )
}
