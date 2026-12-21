import { useEffect } from 'react'
import { X } from 'lucide-react'

export default function ConfirmDialog({ open, title = 'Confirm', message, confirmLabel = 'Delete', cancelLabel = 'Cancel', onConfirm, onCancel, danger = true }) {
  useEffect(() => {
    if (!open) return undefined
    function onKey(e) {
      if (e.key === 'Escape') onCancel?.()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onCancel])

  if (!open) return null
  return (
    <div
      className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onCancel?.() }}
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="w-full max-w-sm rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
        <div className="flex items-start justify-between gap-3">
          <h3 className="text-lg font-bold text-[color:var(--text)]">{title}</h3>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Close"
            className="grid h-8 w-8 shrink-0 place-items-center rounded-xl bg-[color:var(--glass)] text-[color:var(--text-muted)] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]"
          >
            <X size={16} />
          </button>
        </div>
        <p className="mt-2 text-sm text-[color:var(--text-soft)]">{message}</p>
        <div className="mt-5 flex justify-end gap-2">
          <button onClick={onCancel} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]" type="button">{cancelLabel}</button>
          <button onClick={onConfirm} className={`rounded-xl px-4 py-2 text-sm font-semibold text-white ${danger ? 'bg-red-500 hover:bg-red-600' : 'bg-emerald-500 hover:bg-emerald-600'}`} type="button">{confirmLabel}</button>
        </div>
      </div>
    </div>
  )
}
