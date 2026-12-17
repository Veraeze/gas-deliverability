import { useId, type ReactNode } from 'react'
import type { Issue } from '../types/api'
import './Field.css'

interface Props {
  label: ReactNode
  value: string
  onChange: (value: string) => void
  unit?: string
  hint?: string
  required?: boolean
  numeric?: boolean
  type?: 'text' | 'date'
  issues?: Issue[]
  placeholder?: string
}

/** One ruled datasheet cell: small label on top, the value below, unit on the right. */
export function Field({ label, value, onChange, unit, hint, required, numeric, type = 'text', issues = [], placeholder }: Props) {
  const id = useId()
  const messageId = `${id}-messages`
  const severity = issues.some((i) => i.severity === 'error') ? 'error' : issues.length ? 'warning' : null

  return (
    <div className={`field${severity ? ` field--${severity}` : ''}`}>
      <label className="field__label micro" htmlFor={id}>
        {label}
        {required && <span className="field__required" aria-hidden="true"> *</span>}
      </label>
      <div className="field__control">
        <input
          id={id}
          className={`field__input${numeric ? ' num' : ''}`}
          type={type}
          value={value}
          inputMode={numeric ? 'decimal' : undefined}
          autoComplete="off"
          required={required}
          placeholder={placeholder}
          aria-invalid={severity === 'error' || undefined}
          aria-describedby={issues.length || hint ? messageId : undefined}
          onChange={(event) => onChange(event.target.value)}
        />
        {unit && <span className="field__unit num">{unit}</span>}
      </div>
      {(hint || issues.length > 0) && (
        <div id={messageId} className="field__messages">
          {issues.map((issue, index) => (
            <p key={index} className={`field__message field__message--${issue.severity}`}>
              {issue.message}
            </p>
          ))}
          {hint && issues.length === 0 && <p className="field__hint">{hint}</p>}
        </div>
      )}
    </div>
  )
}
