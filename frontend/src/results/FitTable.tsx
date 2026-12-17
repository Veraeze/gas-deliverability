import type { AnalysisResponse } from '../types/api'
import { fixed, signed } from '../lib/format'
import './FitTable.css'

/** Measured against predicted rate for every test, with residuals on both scales. */
export function FitTable({ result }: { result: AnalysisResponse }) {
  return (
    <div className="table-scroll">
      <table className="fit-table">
        <caption className="visually-hidden">Measured and predicted gas rates with residuals</caption>
        <thead>
          <tr className="fit-table__groups">
            <th colSpan={3} />
            <th colSpan={2} className="micro">
              Model
            </th>
            <th colSpan={3} className="micro">
              Residual
            </th>
          </tr>
          <tr>
            <th scope="col" className="micro">Test</th>
            <th scope="col" className="micro"><span className="sym">Pwf</span><span className="unit num">psia</span></th>
            <th scope="col" className="micro"><span className="sym">q</span> measured<span className="unit num">Mscf/d</span></th>
            <th scope="col" className="micro"><span className="sym">Δp²</span><span className="unit num">psia²</span></th>
            <th scope="col" className="micro"><span className="sym">q</span> predicted<span className="unit num">Mscf/d</span></th>
            <th scope="col" className="micro">Log<span className="unit num">in ln q</span></th>
            <th scope="col" className="micro">Rate<span className="unit num">Mscf/d</span></th>
            <th scope="col" className="micro">Rate<span className="unit num">%</span></th>
          </tr>
        </thead>
        <tbody>
          {result.observations.map((o) => (
            <tr key={o.row} className={o.use_in_fit ? undefined : 'fit-table__excluded'}>
              <th scope="row">
                {o.test_id}
                {!o.use_in_fit && <span className="fit-table__tag">excluded</span>}
              </th>
              <td className="num">{fixed(o.flowing_bhp_psia, 1)}</td>
              <td className="num">{fixed(o.gas_rate_mscf_d, 1)}</td>
              <td className="num">{fixed(o.delta_p_squared_psia2)}</td>
              <td className="num">{fixed(o.predicted_rate_mscf_d, 1)}</td>
              <td className="num">{signed(o.residual_log, 4)}</td>
              <td className="num">{signed(o.residual_mscf_d, 1)}</td>
              <td className="num">{signed(o.residual_percent, 2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
