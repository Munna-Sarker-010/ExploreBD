import { useMemo, useState, useEffect } from 'react'

const API_KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY || import.meta.env.VITE_GOOGLE_MAP_API_KEY || ''

export default function GoogleMapView({ query, lat, lng, title = 'Google Maps', heightClass = 'h-[320px]' }) {
  const [expanded, setExpanded] = useState(false)
  const searchQuery = query || (lat && lng ? `${lat},${lng}` : '')
  const embedUrl = useMemo(() => {
    if (!API_KEY || !searchQuery) return null
    // Use the Maps Embed API (requires key). Falls back to search link otherwise.
    return `https://www.google.com/maps/embed/v1/place?key=${encodeURIComponent(API_KEY)}&q=${encodeURIComponent(searchQuery)}`
  }, [searchQuery])

  const openUrl = lat && lng
    ? `https://www.google.com/maps/search/?api=1&query=${lat},${lng}`
    : `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(searchQuery || '')}`

  useEffect(() => {
    if (!expanded) return undefined
    const onKey = (e) => { if (e.key === 'Escape') setExpanded(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [expanded])

  if (!searchQuery) {
    return (
      <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 text-xs text-[color:var(--text-muted)]">
        No location selected for the map.
      </div>
    )
  }

  const containerClass = expanded
    ? 'fixed inset-0 z-[200] flex flex-col bg-[color:var(--bg-1,#0b1220)] p-3 sm:p-5'
    : 'rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 backdrop-blur-xl'

  return (
    <div className={containerClass}>
      <div className="mb-2 flex items-center justify-between gap-2">
        <div className="text-sm font-semibold">{title}</div>
        <div className="flex gap-2">
          <a
            href={openUrl}
            target="_blank"
            rel="noreferrer"
            className="rounded-xl bg-[color:var(--glass)] px-3 py-1.5 text-[11px] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
          >
            Open in Google Maps ↗
          </a>
          <button
            type="button"
            onClick={() => setExpanded((v) => !v)}
            className="rounded-lg bg-emerald-500/15 px-3 py-1 text-[11px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40 hover:bg-emerald-500/25"
          >
            {expanded ? '✕ Close (Esc)' : '⛶ Maximize'}
          </button>
        </div>
      </div>
      {embedUrl ? (
        <iframe
          title={title}
          src={embedUrl}
          className={`${expanded ? 'flex-1 min-h-0' : heightClass} w-full rounded-2xl border-0`}
          loading="lazy"
          referrerPolicy="no-referrer-when-downgrade"
          allowFullScreen
        />
      ) : (
        <div className={`grid place-items-center rounded-2xl border border-dashed border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 text-center text-xs text-[color:var(--text-muted)] ${expanded ? 'flex-1 min-h-0' : heightClass}`}>
          <div>
            <div className="font-semibold text-[color:var(--text-soft)]">Google Maps API key not set</div>
            <div className="mt-1">
              Add <code className="rounded bg-black/30 px-1.5 py-0.5">VITE_GOOGLE_MAPS_API_KEY</code> to your
              <code className="rounded bg-black/30 px-1.5 py-0.5">.env</code> to embed a live map here.
            </div>
            <div className="mt-2">Use the button above to open the location in Google Maps.</div>
          </div>
        </div>
      )}
    </div>
  )
}
