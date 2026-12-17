import { longDate } from '../lib/format'
import './TitleBlock.css'

interface Props {
  wellName: string
  fieldName: string
  reservoirZone: string
  analysisDate: string
}

/** The datasheet title block. It fills in live from the well details. */
export function TitleBlock({ wellName, fieldName, reservoirZone, analysisDate }: Props) {
  const cells = [
    { label: 'Well', value: wellName },
    { label: 'Field', value: fieldName },
    { label: 'Zone', value: reservoirZone },
    { label: 'Date', value: /^\d{4}-\d{2}-\d{2}$/.test(analysisDate) ? longDate(analysisDate) : '' },
  ]
  return (
    <header className="title-block">
      <div className="title-block__brand">
        <svg className="title-block__mark" viewBox="0 0 32 32" aria-hidden="true">
          <rect x="1" y="1" width="30" height="30" fill="none" stroke="currentColor" strokeWidth="2" />
          <path d="M6 6 C 16 7, 24 14, 26 26" fill="none" stroke="var(--signal)" strokeWidth="2.5" />
          <circle cx="12" cy="7.6" r="2" fill="currentColor" />
          <circle cx="18" cy="10.2" r="2" fill="currentColor" />
          <circle cx="22.4" cy="15" r="2" fill="currentColor" />
        </svg>
        <div>
          <h1 className="title-block__title">Gas well deliverability</h1>
          <p className="title-block__subtitle">Rawlins–Schellhardt back-pressure analysis</p>
        </div>
      </div>
      {cells.map((cell) => (
        <div key={cell.label} className="title-block__cell">
          <span className="micro">{cell.label}</span>
          <span className={`title-block__value num${cell.value.trim() ? '' : ' title-block__value--empty'}`}>
            {cell.value.trim() || '—'}
          </span>
        </div>
      ))}
      <div className="title-block__cell title-block__cell--units">
        <span className="micro">Units</span>
        <span className="title-block__value num">psia · Mscf/d</span>
      </div>
    </header>
  )
}
