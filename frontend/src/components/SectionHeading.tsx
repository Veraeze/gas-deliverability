import type { ReactNode } from 'react'
import './SectionHeading.css'

interface Props {
  title: string
  id?: string
  aside?: ReactNode
}

export function SectionHeading({ title, id, aside }: Props) {
  return (
    <div className="section-heading">
      <h2 className="section-heading__title" id={id}>
        {title}
      </h2>
      {aside && <span className="section-heading__aside">{aside}</span>}
    </div>
  )
}
