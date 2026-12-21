import { useEffect, useRef, useState } from 'react'

function addDaysIso(start, offset) {
  if (!start) return ''
  const d = new Date(`${start}T00:00:00`)
  if (Number.isNaN(d.getTime())) return ''
  d.setDate(d.getDate() + offset)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function daysBetweenInclusive(start, end) {
  if (!start || !end) return null
  const a = new Date(`${start}T00:00:00`)
  const b = new Date(`${end}T00:00:00`)
  if (Number.isNaN(a.getTime()) || Number.isNaN(b.getTime())) return null
  const diff = Math.round((b - a) / 86400000) + 1
  return diff >= 1 ? diff : null
}
import toast from 'react-hot-toast'
import { useNavigate } from 'react-router-dom'
import { createApiClient } from '../lib/apiClient.js'
import { useAuth } from '../state/auth/AuthProvider.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import TripResultsModal from '../components/trip/TripResultsModal.jsx'

export default function TripsPage({ mode = 'landing' }) {
  const navigate = useNavigate()
  const { user, authLoading, openAuthModal } = useAuth()
  const [trips, setTrips] = useState([])
  const [tab, setTab] = useState('generated')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState(null)
  const [detail, setDetail] = useState(null)
  const [detailLoading, setDetailLoading] = useState(false)
  const [planOpen, setPlanOpen] = useState(false)
  const [planResult, setPlanResult] = useState(null)
  const [selectedPlace, setSelectedPlace] = useState(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [pendingDeleteId, setPendingDeleteId] = useState(null)
  const [createOpen, setCreateOpen] = useState(false)

  async function fetchAutocomplete({ query, kind }) {
    const api = createApiClient()
    const res = await api.get('/api/places/autocomplete', { params: { query, kind } })
    return res.data?.suggestions || []
  }

  const [createForm, setCreateForm] = useState({ name: '', origin: '', destination: '', startDate: '', endDate: '', duration: '', transportMode: 'Auto' })
  const [originQuery, setOriginQuery] = useState('')
  const [destQuery, setDestQuery] = useState('')
  const [originSuggestions, setOriginSuggestions] = useState([])
  const [destSuggestions, setDestSuggestions] = useState([])
  const [originLoading, setOriginLoading] = useState(false)
  const [destLoading, setDestLoading] = useState(false)
  const originSelectedValue = useRef(null)
  const destSelectedValue = useRef(null)
  const originTimer = useRef(null)
  const destTimer = useRef(null)
  const originBoxRef = useRef(null)
  const destBoxRef = useRef(null)
  const hasBothDatesCreate = Boolean(createForm.startDate && createForm.endDate)
  const computedDaysCreate = hasBothDatesCreate ? daysBetweenInclusive(createForm.startDate, createForm.endDate) : null
  const [creating, setCreating] = useState(false)

  useEffect(() => setOriginQuery(createForm.origin), [createForm.origin])
  useEffect(() => setDestQuery(createForm.destination), [createForm.destination])

  useEffect(() => {
    if (originSelectedValue.current && originQuery === originSelectedValue.current) {
      setOriginSuggestions([])
      setOriginLoading(false)
      return undefined
    }
    if (!originQuery.trim()) {
      setOriginSuggestions([])
      originSelectedValue.current = null
      setOriginLoading(false)
      return undefined
    }
    setOriginLoading(true)
    clearTimeout(originTimer.current)
    originTimer.current = setTimeout(async () => {
      try {
        const suggestions = await fetchAutocomplete({ query: originQuery, kind: 'origin' })
        setOriginSuggestions(suggestions)
      } catch (e) {
        setOriginSuggestions([])
      } finally {
        setOriginLoading(false)
      }
    }, 350)
    return () => clearTimeout(originTimer.current)
  }, [originQuery])

  useEffect(() => {
    if (destSelectedValue.current && destQuery === destSelectedValue.current) {
      setDestSuggestions([])
      setDestLoading(false)
      return undefined
    }
    if (!destQuery.trim()) {
      setDestSuggestions([])
      destSelectedValue.current = null
      setDestLoading(false)
      return undefined
    }
    setDestLoading(true)
    clearTimeout(destTimer.current)
    destTimer.current = setTimeout(async () => {
      try {
        const suggestions = await fetchAutocomplete({ query: destQuery, kind: 'destination' })
        setDestSuggestions(suggestions)
      } catch (e) {
        setDestSuggestions([])
      } finally {
        setDestLoading(false)
      }
    }, 350)
    return () => clearTimeout(destTimer.current)
  }, [destQuery])

  useEffect(() => {
    if (authLoading) return
    if (!user) {
      openAuthModal('signin')
      return
    }
    loadTrips().finally(() => setLoading(false))
  }, [authLoading, user, openAuthModal])

  async function geocode(q) {
    try {
      const api = createApiClient()
      const res = await api.get('/api/geocode', { params: { q } })
      return res.data || {}
    } catch (e) { return { lat: null, lng: null } }
  }

  async function createCustomTour(e) {
    e.preventDefault()
    if (!createForm.origin || !createForm.destination) return
    setCreating(true)
    try {
      const api = createApiClient()
      const hasBothDates = Boolean(createForm.startDate && createForm.endDate)
      const numDays = hasBothDates ? (computedDaysCreate || 1) : (createForm.duration ? Number(createForm.duration) : 1)
      const endDate = createForm.endDate || (createForm.startDate && numDays ? (() => { const dt = new Date(`${createForm.startDate}T00:00:00`); dt.setDate(dt.getDate() + numDays - 1); const y = dt.getFullYear(); const m = String(dt.getMonth()+1).padStart(2,'0'); const dd = String(dt.getDate()).padStart(2,'0'); return `${y}-${m}-${dd}` })() : '')
      const daysArr = Array.from({ length: numDays }, (_, i) => ({ title: `Day ${i + 1}` }))
      const res = await api.post('/api/tours', {
        name: createForm.name || `${createForm.origin} to ${createForm.destination}`,
        origin: createForm.origin,
        destination: createForm.destination,
        startDate: createForm.startDate,
        endDate,
        budget: 0,
        transportMode: createForm.transportMode,
        days: daysArr,
        stops: [],
        legs: [],
        expenses: [],
        deposited: 0,
      })
      setCreateOpen(false)
      setCreateForm({ name: '', origin: '', destination: '', startDate: '', endDate: '', duration: '', transportMode: 'Auto' })
      await loadTrips()
      navigate(`/created-trips/${res.data.tourId}`)
    } catch (e) { toast.error('Failed to create trip') }
    finally { setCreating(false) }
  }

  async function loadTrips() {
    const api = createApiClient()
    try {
      const res = await api.get('/api/tours')
      setTrips(res.data?.tours || [])
    } catch (e) { setTrips([]) }
  }

  function askDeleteTrip(id) {
    setPendingDeleteId(id)
    setConfirmOpen(true)
  }

  async function deleteTrip() {
    if (!pendingDeleteId) return
    const id = pendingDeleteId
    setConfirmOpen(false)
    setPendingDeleteId(null)
    try {
      const api = createApiClient()
      await api.delete(`/api/tours/${id}`)
      setTrips((prev) => prev.filter((t) => t.tourId !== id))
      if (selected?.tourId === id) { setSelected(null); setDetail(null) }
    } catch (e) {
      toast.error('Delete failed')
    }
  }

  async function openTrip(t) {
    setSelected(t)
    setDetail(null)
    setDetailLoading(true)
    try {
      const api = createApiClient()
      // Fetch full tour record so saved plan data (aiPlan/aiItineraryId) is available.
      let full = t
      try {
        const tr = await api.get(`/api/tours/${t.tourId}`)
        full = { ...t, ...(tr.data || {}) }
      } catch (e) { full = t }
      let d = {}
      const aiItinId = full.aiItineraryId || t.aiItineraryId
      if (aiItinId) {
        try {
          const res = await api.get(`/api/itineraries/${aiItinId}`)
          d = res.data || {}
        } catch (e) { d = {} }
      }
      setDetail(d)
      const ai = full.aiPlan || t.aiPlan || {}
      t = full
      const days = ai.itineraryDays || d.optimizedItinerary?.days || []
      const pseudoPkg = {
        id: (t.packageTier || 'standard').toLowerCase(),
        name: ai.packageName || t.name,
        tier: t.packageTier || 'Standard',
        description: ai.description || '',
        numDays: days.length || 1,
        nights: ai.nights ?? d.nights ?? 0,
        tripType: ai.tripType || d.tripType || '',
        transport: (t.routes && t.routes[0]) || (ai.routes && ai.routes[0]) || (d.routes && d.routes[0]) || null,
        transportMode: t.transportMode || ai.transportMode || '',
        transportClass: t.transportClass || ai.transportClass || '',
        hotelTier: ai.hotelTier || '',
        hotels: t.hotels || ai.hotels || d.hotels || [],
        selectedHotel: t.selectedHotel || ai.selectedHotel || d.selectedHotel || null,
        itinerary: { days },
        costBreakdown: ai.costBreakdown || {},
        costRange: ai.costRange || null,
        stops: t.stops || ai.stops || [],
        durationNote: ai.durationNote || d.durationNote || '',
        recommendedDays: ai.recommendedDays || d.recommendedDays || null,
        aiRecommendations: ai.aiRecommendations || d.aiRecommendations || '',
        budgetSuggestions: ai.budgetSuggestions || d.budgetSuggestions || '',
        costPredictor: ai.costPredictor || d.costPredictor || '',
      }
      setPlanResult({
        packages: [pseudoPkg],
        weatherInsights: ai.weatherInsights || d.weatherInsights || '',
        weatherAvailable: Boolean(ai.weatherAvailable || d.weatherAvailable),
        durationNote: ai.durationNote || d.durationNote || '',
        recommendedDays: ai.recommendedDays || d.recommendedDays || null,
        aiRecommendations: ai.aiRecommendations || d.aiRecommendations || '',
        budgetSuggestions: ai.budgetSuggestions || d.budgetSuggestions || '',
        suggestedDestination: t.destination,
      })
      setSelectedPlace({ name: t.destination })
      setPlanOpen(true)
    } catch (e) {
      setDetail(null)
    } finally {
      setDetailLoading(false)
    }
  }

  if (authLoading) return <div className="p-6 text-center">Checking session...</div>
  if (!user) return <div className="p-6 text-center">Please sign in to view your trips.</div>

  return (
    <main className="mx-auto max-w-6xl px-4 pb-20">
      <div className="mb-4 flex items-center gap-3">
        <button className="rounded-xl bg-[color:var(--glass)] px-3 py-1.5 text-sm ring-1 ring-[color:var(--glass-border)]" onClick={() => { if (window.history.length > 1) navigate(-1); else navigate('/') }} type="button">← Back</button>
        <div>
          <h1 className="text-2xl font-extrabold">My Trips</h1>
          <p className="text-xs text-[color:var(--text-muted)]">Saved plans and custom trips.</p>
        </div>
        {mode === 'custom' ? (
          <button className="ml-auto rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2 text-sm font-semibold text-white" onClick={() => setCreateOpen(true)} type="button">+ Create custom trip</button>
        ) : null}
        {mode === 'saved' ? (
          <button className="ml-auto rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2 text-sm font-semibold text-white" onClick={() => navigate('/plan')} type="button">Plan a Trip</button>
        ) : null}
      </div>

      {mode === 'landing' ? (
        <div className="grid gap-4 md:grid-cols-2">
          <button type="button" onClick={() => navigate('/trips/saved')} className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 text-left backdrop-blur-xl transition hover:bg-[color:var(--glass-hover)]">
            <div className="text-lg font-bold">Saved trips</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Trips you saved from generated plans.</div>
          </button>
          <button type="button" onClick={() => navigate('/trips/custom')} className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 text-left backdrop-blur-xl transition hover:bg-[color:var(--glass-hover)]">
            <div className="text-lg font-bold">Created trips</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Trips you created and edit yourself.</div>
          </button>
        </div>
      ) : null}

      {mode !== 'landing' ? (
        <>
          {loading ? <div className="text-sm text-[color:var(--text-muted)]">Loading trips...</div> : null}

          {!loading && trips.filter((t) => (t.kind || (t.aiItineraryId ? 'generated' : 'custom')) === (mode === 'saved' ? 'generated' : 'custom')).length === 0 ? (
            <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 text-center">
              <div className="text-sm text-[color:var(--text-muted)]">No trips yet.</div>
            </div>
          ) : null}

          <div className="grid gap-4 md:grid-cols-2">
            {trips.filter((t) => (t.kind || (t.aiItineraryId ? 'generated' : 'custom')) === (mode === 'saved' ? 'generated' : 'custom')).map((t) => (
          <div
            key={t.tourId}
            onClick={() => {
              const kind = t.kind || (t.aiItineraryId ? 'generated' : 'custom')
              if (kind === 'generated') openTrip(t)
              else navigate(`/created-trips/${t.tourId}`)
            }}
            className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-5 text-left backdrop-blur-xl transition hover:bg-[color:var(--glass-hover)] cursor-pointer"
          >
            <div className="flex items-start justify-between gap-2">
              <div>
                <div className="text-xs mb-1 inline-block rounded-full bg-[color:var(--glass-strong)] px-2 py-0.5 ring-1 ring-[color:var(--glass-border)]">{ (t.kind || (t.aiItineraryId ? 'generated' : 'custom')) === 'generated' ? 'Saved plan' : 'Custom trip' }</div>
                <div className="text-sm font-semibold">{t.name || `${t.origin} → ${t.destination}`}</div>
                <div className="mt-1 text-xs text-[color:var(--text-muted)]">{t.origin} → {t.destination}</div>
                <div className="mt-1 text-xs text-[color:var(--text-muted)]">{t.startDate} to {t.endDate}</div>
              </div>
              <button
                onClick={(e) => { e.stopPropagation(); askDeleteTrip(t.tourId) }}
                className="rounded-xl bg-red-500/20 px-3 py-1 text-xs text-red-300 hover:bg-red-500/30"
                type="button"
              >Delete</button>
            </div>
          </div>
        ))}
      </div>
        </>
      ) : null}

      {selected?.tourId ? (
        <div className="mt-2 flex justify-end">
          <button onClick={() => askDeleteTrip(selected.tourId)} className="rounded-xl bg-red-500/20 px-3 py-1 text-xs text-red-300 hover:bg-red-500/30" type="button">Delete trip</button>
        </div>
      ) : null}
      <TripResultsModal
        open={planOpen}
        onClose={() => setPlanOpen(false)}
        matches={null}
        matchesLoading={false}
        matchesError={null}
        originLabel={selected?.origin || ''}
        selectedCategories={[]}
        selectedTierIds={[]}
        mode="plan"
        listKind="list"
        nearby={null}
        nearbyLoading={false}
        nearbyError={null}
        selectedPlace={selectedPlace}
        onPickPlace={() => {}}
        onBackToList={() => setPlanOpen(false)}
        planLoading={false}
        planResult={planResult}
        planError={null}
        hasDates={Boolean(selected?.startDate && selected?.endDate)}
        onSave={() => {}}
        saving={false}
        onRetryPlan={null}
        onRetryMatches={null}
        readOnly={true}
      />
      {createOpen ? (
        <div className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setCreateOpen(false) }}>
          <div className="w-full max-w-lg rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-[color:var(--text)]">Create custom trip</h3>
            <p className="mt-1 text-xs text-[color:var(--text-muted)]">Origin, destination, dates or duration, and transport mode.</p>
            <form onSubmit={createCustomTour} className="mt-6 grid gap-4 md:grid-cols-2">
              <div ref={originBoxRef} className="relative md:col-span-1">
                <label className="text-sm text-[color:var(--text-soft)]">
                  Origin
                  <input
                    className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                    value={originQuery}
                    onChange={(e) => {
                      originSelectedValue.current = null
                      setOriginQuery(e.target.value)
                      setCreateForm((f) => ({ ...f, origin: e.target.value }))
                    }}
                    onBlur={() => setTimeout(() => setOriginSuggestions([]), 150)}
                    placeholder="Division, district or upazila"
                    required
                  />
                </label>
                {originQuery.trim() && (originLoading || originSuggestions.length) ? (
                  <div className="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-2xl bg-[color:var(--bg-1)] p-2 shadow-lg ring-1 ring-[color:var(--glass-border)] backdrop-blur-xl">
                    {originLoading ? (
                      <div className="px-2 py-1 text-xs text-[color:var(--text-muted)]">Searching...</div>
                    ) : (
                      originSuggestions.slice(0, 10).map((s, idx) => (
                        <button
                          key={idx}
                          type="button"
                          className="w-full rounded-xl px-2 py-2 text-left text-xs text-[color:var(--text-soft)] hover:bg-[color:var(--glass-hover)]"
                          onMouseDown={(e) => {
                            e.preventDefault()
                            const desc = s.description || s.label || String(s)
                            originSelectedValue.current = desc
                            setOriginQuery(desc)
                            setCreateForm((f) => ({ ...f, origin: desc }))
                            setOriginSuggestions([])
                          }}
                        >
                          <div>{s.description || s.label || String(s)}</div>
                          {s.subtitle ? (
                            <div className="text-[10px] text-[color:var(--text-muted)]">{s.subtitle}</div>
                          ) : null}
                        </button>
                      ))
                    )}
                  </div>
                ) : null}
              </div>

              <div ref={destBoxRef} className="relative md:col-span-1">
                <label className="text-sm text-[color:var(--text-soft)]">
                  Destination (optional)
                  <input
                    className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                    value={destQuery}
                    onChange={(e) => {
                      destSelectedValue.current = null
                      setDestQuery(e.target.value)
                      setCreateForm((f) => ({ ...f, destination: e.target.value }))
                    }}
                    onBlur={() => setTimeout(() => setDestSuggestions([]), 150)}
                    placeholder="Type a destination, or pick a nearby idea"
                  />
                </label>
                {destQuery.trim() && (destLoading || destSuggestions.length) ? (
                  <div className="absolute z-20 mt-1 max-h-64 w-full overflow-auto rounded-2xl bg-[color:var(--bg-1)] p-2 shadow-lg ring-1 ring-[color:var(--glass-border)] backdrop-blur-xl">
                    {destLoading ? (
                      <div className="px-2 py-1 text-xs text-[color:var(--text-muted)]">Searching...</div>
                    ) : (
                      destSuggestions.slice(0, 10).map((s, idx) => (
                        <button
                          key={idx}
                          type="button"
                          className="w-full rounded-xl px-2 py-2 text-left text-xs text-[color:var(--text-soft)] hover:bg-[color:var(--glass-hover)]"
                          onMouseDown={(e) => {
                            e.preventDefault()
                            const desc = s.description || s.label || String(s)
                            destSelectedValue.current = desc
                            setDestQuery(desc)
                            setCreateForm((f) => ({ ...f, destination: desc }))
                            setDestSuggestions([])
                          }}
                        >
                          <div>{s.description || s.label || String(s)}</div>
                          {s.subtitle ? (
                            <div className="text-[10px] text-[color:var(--text-muted)]">{s.subtitle}</div>
                          ) : null}
                        </button>
                      ))
                    )}
                  </div>
                ) : null}
              </div>

              <label className="text-sm text-[color:var(--text-soft)]">
                Start Date (optional)
                <input
                  className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  type="date"
                  value={createForm.startDate}
                  onChange={(e) => {
                    const value = e.target.value
                    setCreateForm((f) => ({ ...f, startDate: value, endDate: value ? f.endDate : '' }))
                  }}
                  min={new Date().toISOString().split('T')[0]}
                />
              </label>

              <label className="text-sm text-[color:var(--text-soft)]">
                End Date (optional)
                <input
                  className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  type="date"
                  value={createForm.endDate}
                  disabled={!createForm.startDate}
                  onChange={(e) => {
                    const value = e.target.value
                    if (value && createForm.startDate && value < createForm.startDate) return
                    setCreateForm((f) => ({ ...f, endDate: value }))
                  }}
                  min={createForm.startDate || new Date().toISOString().split('T')[0]}
                />
              </label>

              <label className="text-sm text-[color:var(--text-soft)]">
                Duration in days (optional)
                <input
                  className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  type="number"
                  value={hasBothDatesCreate ? (computedDaysCreate ?? '') : createForm.duration}
                  disabled={hasBothDatesCreate}
                  onChange={(e) => {
                    const raw = e.target.value
                    if (raw === '') {
                      setCreateForm((f) => ({ ...f, duration: '' }))
                      return
                    }
                    const n = Math.max(1, Math.min(30, Math.floor(Number(raw) || 1)))
                    setCreateForm((f) => ({ ...f, duration: String(n) }))
                  }}
                  min={1}
                  max={30}
                  placeholder="Auto (recommended)"
                />
              </label>

              <label className="text-sm text-[color:var(--text-soft)]">
                Transport Mode
                <select
                  className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  value={createForm.transportMode}
                  onChange={(e) => setCreateForm((f) => ({ ...f, transportMode: e.target.value }))}
                >
                  <option value="Auto">Auto (suggested by budget)</option>
                  <option value="Flight">Flight</option>
                  <option value="Train">Train</option>
                  <option value="Bus">Bus</option>
                </select>
              </label>

              <div className="md:col-span-2 flex gap-2">
                <button type="submit" disabled={creating} className="rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-2 text-sm font-semibold text-white">{creating ? 'Creating...' : 'Create custom trip'}</button>
                <button type="button" onClick={() => setCreateOpen(false)} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)]">Cancel</button>
              </div>
            </form>
          </div>
        </div>
      ) : null}
      <ConfirmDialog open={confirmOpen} title="Delete trip" message="Are you sure you want to delete this trip? This cannot be undone." onConfirm={deleteTrip} onCancel={() => { setConfirmOpen(false); setPendingDeleteId(null) }} />
    </main>
  )
}
