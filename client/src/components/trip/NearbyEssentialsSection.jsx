import { useEffect, useState } from 'react'
import { createPortal } from 'react-dom'
import { createApiClient } from '../../lib/apiClient.js'
import GoogleMapView from '../GoogleMapView.jsx'

const CATEGORIES = [
  { key: 'hospital', label: 'Hospitals', dataKey: 'hospitals' },
  { key: 'fire', label: 'Fire Services', dataKey: 'fireServices' },
  { key: 'police', label: 'Police Stations', dataKey: 'policeStations' },
  { key: 'hotel', label: 'Hotels', dataKey: 'hotels' },
  { key: 'restaurant', label: 'Restaurants', dataKey: 'restaurants' },
]

function PlaceRow({ place }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl bg-[color:var(--glass)] px-3 py-2 text-xs ring-1 ring-[color:var(--glass-border)]">
      <div className="min-w-0">
        <div className="truncate font-semibold text-[color:var(--text)]">{place.name}</div>
        {place.phone ? (
          <div className="text-[10px] text-[color:var(--text-muted)]">📞 {place.phone}</div>
        ) : null}
        {place.address ? (
          <div className="truncate text-[10px] text-[color:var(--text-muted)]">{place.address}</div>
        ) : null}
      </div>
      <a
        href={place.mapsLink}
        target="_blank"
        rel="noreferrer"
        className="shrink-0 rounded-lg bg-emerald-500/15 px-2.5 py-1 text-[11px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40 hover:bg-emerald-500/25"
      >
        Map ↗
      </a>
    </div>
  )
}

export default function NearbyEssentialsSection({ destination }) {
  const [open, setOpen] = useState(null) // category key
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  async function load() {
    if (data || loading) return
    setLoading(true)
    setError(null)
    try {
      const api = createApiClient()
      let lat, lon
      try {
        const g = await api.get('/api/geocode', { params: { q: destination } })
        lat = g.data?.lat
        lon = g.data?.lng
      } catch (e) {
        lat = null
        lon = null
      }
      if (!lat || !lon) {
        setError('Could not locate this destination for nearby search.')
        setLoading(false)
        return
      }
      const res = await api.get('/api/nearby-essentials', { params: { lat, lon } })
      setData(res.data || {})
    } catch (e) {
      setError(e.response?.data?.detail || 'Could not load nearby essentials.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    setData(null)
    setError(null)
    setOpen(null)
  }, [destination])

  useEffect(() => {
    if (open && !data && !loading) load()
  }, [open, destination]) // eslint-disable-line react-hooks/exhaustive-deps

  if (!destination) return null

  function countFor(cat) {
    const list = data?.[cat.dataKey] || []
    return list.length
  }

  const activeCat = CATEGORIES.find((c) => c.key === open)
  const activeList = activeCat ? (data?.[activeCat.dataKey] || []) : []

  return (
    <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4">
      <div className="mb-3 text-sm font-semibold">Nearby essentials & emergency</div>
      {data?.emergencyNumbers ? (
        <div className="mb-3 flex flex-wrap gap-2 text-[11px]">
          <span className="rounded-full bg-red-500/15 px-3 py-1 text-red-200 ring-1 ring-red-400/40">
            Emergency: {data.emergencyNumbers.national_emergency}
          </span>
          <span className="rounded-full bg-orange-500/15 px-3 py-1 text-orange-200 ring-1 ring-red-400/40">
            Fire: {data.emergencyNumbers.fire_service}
          </span>
          <span className="rounded-full bg-emerald-500/15 px-3 py-1 text-emerald-200 ring-1 ring-emerald-400/40">
            Ambulance: {data.emergencyNumbers.ambulance}
          </span>
          <span className="rounded-full bg-blue-500/15 px-3 py-1 text-blue-200 ring-1 ring-blue-400/40">
            Police: {data.emergencyNumbers.police}
          </span>
        </div>
      ) : null}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-5">
        {CATEGORIES.map((cat) => (
          <button
            key={cat.key}
            type="button"
            onClick={() => setOpen(cat.key)}
            className="flex items-center justify-between rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-3 text-left transition hover:bg-[color:var(--glass-hover)]"
          >
            <div>
              <div className="text-sm font-semibold text-[color:var(--text)]">{cat.label}</div>
              <div className="text-[11px] text-[color:var(--text-muted)]">
                {data ? `${countFor(cat)} nearby` : 'Tap to load'}
              </div>
            </div>
            <span className="text-emerald-300">+</span>
          </button>
        ))}
      </div>
      {loading ? (
        <div className="mt-3 text-xs text-[color:var(--text-muted)]">Loading nearby places...</div>
      ) : error ? (
        <div className="mt-3 text-xs text-red-200">{error}</div>
      ) : null}

      {open && createPortal(
        <div className="fixed inset-0 z-[1300] grid place-items-center p-4" onMouseDown={(e) => { if (e.target === e.currentTarget) setOpen(null) }}>
          <div className="absolute inset-0 bg-black/70 backdrop-blur-md" onClick={() => setOpen(null)} />
          <div className="relative w-full max-w-md rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] p-5 text-[color:var(--text)] shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <h2 className="text-lg font-semibold">{activeCat?.label}</h2>
              <button type="button" onClick={() => setOpen(null)} className="rounded-full p-2 text-[color:var(--text-soft)] hover:bg-[color:var(--glass-hover)]">✕</button>
            </div>
            <div className="mt-4">
              <GoogleMapView query={`${activeCat?.label || ''} near ${destination}`} heightClass="h-[220px]" title={`${activeCat?.label} near ${destination}`} />
              <div className="mt-2 text-[11px] text-[color:var(--text-muted)]">
                {data ? `${activeList.length} nearby ${activeCat?.label?.toLowerCase()}` : 'Loading...'}
              </div>
            </div>
            <div className="mt-4 space-y-2 max-h-[60vh] overflow-auto">
              {loading ? (
                <div className="text-xs text-[color:var(--text-muted)]">Loading...</div>
              ) : error ? (
                <div className="text-xs text-red-200">{error}</div>
              ) : activeList.length === 0 ? (
                <div className="text-xs text-[color:var(--text-muted)]">No nearby {activeCat?.label?.toLowerCase()} found.</div>
              ) : (
                activeList.map((p, i) => <PlaceRow key={i} place={p} />)
              )}
            </div>
          </div>
        </div>,
        document.body
      )}
    </div>
  )
}