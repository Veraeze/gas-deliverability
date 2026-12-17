import './EmptyState.css'

export function EmptyState({ onLoadExample }: { onLoadExample: () => void }) {
  return (
    <div className="empty">
      <p className="empty__equation" aria-label="q equals C times the quantity P r squared minus P w f squared, raised to the power n">
        <span className="empty__q">q</span> = C (P̄<sub>r</sub>² − P<sub>wf</sub>²)<sup>n</sup>
      </p>
      <p className="empty__lead">Stabilised flow-after-flow test · 3 or more points · psia and Mscf/d</p>
      <button type="button" className="text-button" onClick={onLoadExample}>
        Load example test
      </button>
    </div>
  )
}
