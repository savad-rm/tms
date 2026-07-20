import { type ReactNode, useEffect } from 'react'
import { X } from 'lucide-react'

export function Modal({
  title,
  description,
  children,
  onClose,
}: {
  title: string
  description: string
  children: ReactNode
  onClose: () => void
}) {
  useEffect(() => {
    const close = (event: KeyboardEvent) => event.key === 'Escape' && onClose()
    window.addEventListener('keydown', close)
    return () => window.removeEventListener('keydown', close)
  }, [onClose])

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <section className="modal-card" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <header>
          <div><h2 id="modal-title">{title}</h2><p>{description}</p></div>
          <button className="icon-button" onClick={onClose} aria-label="Close dialog"><X size={19}/></button>
        </header>
        {children}
      </section>
    </div>
  )
}
