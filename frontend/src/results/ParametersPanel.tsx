import type { AnalysisResponse } from '../types/api'
import { fixed, percent, scientific } from '../lib/format'
import './ParametersPanel.css'

/**
 * The fitted coefficients and fit statistics as instrument-style readouts.
 * Every statistic states its scale: R² and RMSE are on ln q against ln Δp².
 */
export function ParametersPanel({ result }: { result: AnalysisResponse }) {
  const { parameters: p, fit_statistics: s, aof } = result
  const c = scientific(p.c)
  const [low, high] = p.n_confidence_95
  const typicalScatter = (Math.exp(s.rmse_log) - 1) * 100

  return (
    <div className="readouts">
      <div className="readout">
        <div className="micro">Exponent <span className="sym">n</span></div>
        <div className="readout__value num">{fixed(p.n, 3)}</div>
        <div className="readout__note num">
          95% CI {fixed(low, 3)}–{fixed(high, 3)}
        </div>
      </div>

      <div className="readout">
        <div className="micro">Coefficient <span className="sym">C</span></div>
        <div className="readout__value num">
          {c.mantissa}
          <span className="readout__exp">
            {' '}× 10<sup>{c.exponent}</sup>
          </span>
        </div>
        <div className="readout__note num">
          Mscf/d ÷ (psia²)<sup>{p.n.toFixed(4)}</sup>
        </div>
      </div>

      <div className="readout">
        <div className="micro">R², log scale</div>
        <div className="readout__value num">{fixed(s.r_squared_log, 4)}</div>
        <div className="readout__note">ln q vs ln Δp²</div>
      </div>

      <div className="readout">
        <div className="micro">RMSE, log scale</div>
        <div className="readout__value num">{fixed(s.rmse_log, 4)}</div>
        <div className="readout__note">≈ {fixed(typicalScatter, 1)}% scatter</div>
      </div>

      <div className={`readout readout--aof${aof ? '' : ' readout--empty'}`}>
        <div className="micro">AOF · theoretical</div>
        {aof ? (
          <>
            <div className="readout__value num">
              {fixed(aof.aof_mscf_d)} <span className="readout__unit">Mscf/d</span>
            </div>
            <div className="readout__note">
              At Pwf = 0 psia. Not an operating rate. Test coverage{' '}
              <span className="num">{percent(aof.drawdown_coverage)}</span> of P̄r².
            </div>
          </>
        ) : (
          <>
            <div className="readout__value readout__value--none">—</div>
            <div className="readout__note">Fit rejected.</div>
          </>
        )}
      </div>
    </div>
  )
}
