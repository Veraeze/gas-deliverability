import './LimitationsNote.css'

export function LimitationsNote({ limitations }: { limitations: string[] }) {
  return (
    <ul className="limitations">
      {limitations.map((text, index) => (
        <li key={index}>{text}</li>
      ))}
    </ul>
  )
}
