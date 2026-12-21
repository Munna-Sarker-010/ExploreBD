import { useEffect, useMemo, useState } from 'react'
import { CATEGORY_LABELS } from '../../utils/bdCategories.js'
import RouteMap from '../RouteMap.jsx'
import GoogleMapView from '../GoogleMapView.jsx'
import NearbyEssentialsSection from './NearbyEssentialsSection.jsx'

const PAGE_STEP = 48
const OTHER_UPAZILA = '__other__'
const TIER_LABELS = { cheap: 'Cheap', standard: 'Standard', premium: 'Premium', luxury: 'Luxury' }
const TIER_ORDER = ['cheap', 'standard', 'premium', 'luxury']

function fmt(value) {
  if (typeof value !== 'number' || Number.isNaN(value)) return '--'
  return `৳${Math.round(value).toLocaleString('en-IN')}`
}

function Spinner({ label }) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 py-16 text-center text-sm text-[color:var(--text-muted)]">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-[color:var(--glass-border)] border-t-emerald-400" />
      <div>{label}</div>
    </div>
  )
}

function DayPlan({ days }) {
  if (!Array.isArray(days) || days.length === 0) {
    return <div className="text-xs text-[color:var(--text-muted)]">No day-by-day plan returned.</div>
  }
  return (
    <div className="grid gap-4">
      {days.map((day, idx) => {
        const lines = String(day).split('\n').filter((l) => l.trim())
        const title = lines[0] || `Day ${idx + 1}`
        const activities = lines.slice(1)
        return (
          <div key={idx} className="relative ml-2 border-l-2 border-emerald-500/30 pl-6">
            <div className="absolute -left-[9px] top-0 h-4 w-4 rounded-full border-4 border-[color:var(--bg-1)] bg-emerald-500" />
            <h3 className="mb-2 text-sm font-bold text-emerald-200">{title}</h3>
            <div className="space-y-2">
              {activities.map((act, i) => (
                <div
                  key={i}
                  className="flex gap-2 rounded-xl bg-[color:var(--glass)] px-3 py-2 text-xs text-[color:var(--text-soft)] ring-1 ring-[color:var(--glass-border)]"
                >
                  <span className="shrink-0 text-emerald-400">•</span>
                  <span>{act.replace(/^[•*\-]\s*/, '')}</span>
                </div>
              ))}
            </div>
          </div>
        )
      })}
    </div>
  )
}

function PlaceThumb({ src, alt }) {
  const [failed, setFailed] = useState(false)
  if (!src || failed) {
    return (
      <div className="flex h-28 w-full items-center justify-center bg-gradient-to-br from-emerald-900/60 to-emerald-950/80 text-[11px] text-emerald-200/70">
        ExploreBD
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      className="h-28 w-full object-cover"
      onError={() => setFailed(true)}
    />
  )
}

function CostRows({ cost, costRange }) {
  const r = costRange || {}
  function rangeText(key, fallback) {
    const rr = r[key]
    if (Array.isArray(rr) && rr.length === 2) {
      return `৳${Math.round(rr[0]).toLocaleString('en-IN')} – ৳${Math.round(rr[1]).toLocaleString('en-IN')}`
    }
    return fallback
  }
  const rows = [
    ['Accommodation', cost.nights === 0 ? '৳0 (day trip, no hotel)' : `${rangeText('accommodation', fmt(cost.accommodation))} (${cost.nights} night${cost.nights > 1 ? 's' : ''})`],
    ['Food', rangeText('food', fmt(cost.food))],
    ['Local transport', rangeText('localTransport', fmt(cost.localTransport))],
    ['Sightseeing & activities', rangeText('activities', fmt(cost.activities))],
    ['Round trip travel', rangeText('travel', fmt(cost.travel))],
    ['Miscellaneous (10%)', rangeText('miscellaneous', fmt(cost.miscellaneous))],
  ]
  return (
    <div className="space-y-2 text-xs">
      {rows.map(([label, value]) => (
        <div
          key={label}
          className="flex items-center justify-between gap-3 rounded-xl bg-[color:var(--glass)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]"
        >
          <span className="text-[color:var(--text-soft)]">{label}</span>
          <span className="text-right font-semibold text-[color:var(--text)]">{value}</span>
        </div>
      ))}
      <div className="flex items-center justify-between gap-3 rounded-xl bg-emerald-500/10 px-3 py-2 text-sm ring-1 ring-emerald-400/30">
        <span className="font-semibold">Total (solo)</span>
        <span className="font-extrabold text-emerald-200">{rangeText('total', fmt(cost.total))}</span>
      </div>
      <div className="text-[10px] text-[color:var(--text-muted)]">Budgets are approximate and may vary.</div>
    </div>
  )
}

export default function TripResultsModal({
  open,
  onClose,
  matches,
  matchesLoading,
  matchesError,
  originLabel,
  selectedCategories,
  selectedTierIds,
  mode,
  listKind = 'list',
  nearby,
  nearbyLoading,
  nearbyError,
  onRetryNearby,
  selectedPlace,
  onPickPlace,
  onBackToList,
  planLoading,
  planResult,
  planError,
  hasDates,
  onSave,
  saving,
  onRetryPlan,
  onRetryMatches,
  readOnly = false,
}) {
  const [division, setDivision] = useState('')
  const [district, setDistrict] = useState('')
  const [upazila, setUpazila] = useState('')
  const [visibleCount, setVisibleCount] = useState(PAGE_STEP)
  const [activeTierId, setActiveTierId] = useState('')

  const places = matches?.places || []

  useEffect(() => {
    if (!open) return undefined
    function onKey(e) {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose])

  useEffect(() => {
    setDivision('')
    setDistrict('')
    setUpazila('')
    setVisibleCount(PAGE_STEP)
  }, [matches])

  useEffect(() => {
    setVisibleCount(PAGE_STEP)
    setDivision('')
    setDistrict('')
    setUpazila('')
  }, [mode])

  useEffect(() => {
    const pkgs = planResult?.packages || []
    if (pkgs.length) {
      const wanted = selectedTierIds?.length ? pkgs.find((p) => p.id === selectedTierIds[0]) : null
      setActiveTierId((wanted || pkgs[0]).id)
    } else {
      setActiveTierId('')
    }
  }, [planResult, selectedTierIds])

  const divisions = useMemo(() => {
    const set = new Set()
    places.forEach((p) => { if (p.division) set.add(p.division) })
    return Array.from(set).sort()
  }, [places])

  const districts = useMemo(() => {
    const set = new Set()
    places.forEach((p) => {
      if (!p.district) return
      if (division && p.division !== division) return
      set.add(p.district)
    })
    return Array.from(set).sort()
  }, [places, division])

  // Sub-district options come from the matched places, narrowed by division and district.
  // "Other / not listed" collects places that have no sub-district in the data.
  const upazilas = useMemo(() => {
    const set = new Set()
    let hasMissing = false
    places.forEach((p) => {
      if (division && p.division !== division) return
      if (district && p.district !== district) return
      if (p.upazila) set.add(p.upazila)
      else hasMissing = true
    })
    return { list: Array.from(set).sort(), hasMissing }
  }, [places, division, district])

  const filtered = useMemo(() => {
    return places.filter((p) => {
      if (division && p.division !== division) return false
      if (district && p.district !== district) return false
      if (upazila === OTHER_UPAZILA) return !p.upazila
      if (upazila && p.upazila !== upazila) return false
      return true
    })
  }, [places, division, district, upazila])

  const visible = filtered.slice(0, visibleCount)
  const remaining = filtered.length - visible.length
  const packages = planResult?.packages || []
  const activePkg = packages.find((p) => p.id === activeTierId) || packages[0] || null
  const tiersToShow = selectedTierIds?.length
    ? TIER_ORDER.filter((t) => selectedTierIds.includes(t))
    : TIER_ORDER

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-[120] flex items-center justify-center bg-black/60 p-3 backdrop-blur-sm sm:p-5"
      onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}
      role="dialog"
      aria-modal="true"
      aria-label="Matching places and trip plan"
    >
      <div className="flex max-h-[92vh] w-full max-w-5xl flex-col overflow-hidden rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] shadow-2xl">
        {/* Header */}
        <div className="flex items-start justify-between gap-3 border-b border-[color:var(--glass-border)] px-4 py-3 sm:px-5">
          <div className="min-w-0">
            {mode === 'plan' ? (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={onBackToList}
                  className="rounded-xl bg-[color:var(--glass)] px-3 py-1.5 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                >
                  ← Back
                </button>
                <div className="min-w-0">
                  <div className="truncate text-base font-bold">{selectedPlace?.name || planResult?.suggestedDestination || 'Trip plan'}</div>
                  <div className="truncate text-[11px] text-[color:var(--text-muted)]">
                    {originLabel || 'Origin'} → {selectedPlace?.district || planResult?.suggestedDestination || selectedPlace?.name || 'Destination'}
                  </div>
                </div>
              </div>
            ) : (
              <>
                <div className="text-base font-bold sm:text-lg">
                  {listKind === 'nearby' ? 'Suggested places near you' : 'Matching places for you'}
                </div>
                <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">
                  From {originLabel || nearby?.origin?.label || matches?.origin?.label || 'your origin'} • {listKind === 'nearby' ? 'nearest first' : 'most popular first'}
                  {listKind !== 'nearby' && selectedCategories?.length ? ` • ${selectedCategories.join(', ')}` : ''}
                </div>
              </>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close"
            className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[color:var(--glass)] text-lg leading-none ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
          >
            ×
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 overflow-y-auto px-4 py-4 sm:px-5">
          {mode === 'plan' ? (
            planLoading ? (
              <Spinner label="Building your day-by-day plan..." />
            ) : planError ? (
              <div className="grid gap-3">
                <div className="rounded-2xl border border-red-400/25 bg-red-400/10 px-4 py-3 text-sm text-red-200">
                  {planError}
                </div>
                {onRetryPlan ? (
                  <div>
                    <button
                      type="button"
                      onClick={onRetryPlan}
                      className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                    >
                      Try again
                    </button>
                  </div>
                ) : null}
              </div>
            ) : planResult && activePkg ? (
              <div className="space-y-5">
                {/* Tier tabs */}
                <div className="flex flex-wrap gap-2">
                  {packages.map((p) => {
                    const active = activePkg.id === p.id
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() => setActiveTierId(p.id)}
                        aria-pressed={active}
                        className={
                          'min-w-[72px] flex-1 rounded-xl px-2 py-2.5 text-center text-xs font-semibold transition ring-1 ' +
                          (active
                            ? 'bg-emerald-500/15 text-emerald-100 ring-emerald-400/60'
                            : 'bg-[color:var(--glass)] text-[color:var(--text-soft)] ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]')
                        }
                      >
                        <div>{TIER_LABELS[p.id] || p.tier || p.name}</div>
                        <div className="mt-0.5 text-[10px] font-normal text-[color:var(--text-muted)]">
                          {fmt(p.costBreakdown?.total || 0)}
                        </div>
                      </button>
                    )
                  })}
                </div>

                {/* Duration recommendation */}
                {planResult.durationNote ? (
                  <div
                    className={
                      'rounded-2xl border px-4 py-3 text-xs leading-relaxed ' +
                      (planResult.recommendedDays && planResult.recommendedDays !== activePkg.numDays
                        ? 'border-amber-400/30 bg-amber-400/10 text-amber-100'
                        : 'border-emerald-400/25 bg-emerald-400/10 text-emerald-100')
                    }
                  >
                    <span className="font-semibold">Smart duration: </span>
                    {planResult.durationNote}
                  </div>
                ) : null}

                {/* Package summary */}
                <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="text-sm font-bold">{activePkg.name}</div>
                      <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">{activePkg.description}</div>
                    </div>
                    <div className="text-right">
                      <div className="text-xl font-extrabold text-emerald-200">{fmt(activePkg.costBreakdown?.total || 0)}</div>
                      <div className="text-[10px] text-[color:var(--text-muted)]">total for 1 traveler (solo)</div>
                    </div>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-2 text-[11px]">
                    <span className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1 ring-1 ring-[color:var(--glass-border)]">
                      {activePkg.numDays} day{activePkg.numDays > 1 ? 's' : ''}
                    </span>
                    <span className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1 ring-1 ring-[color:var(--glass-border)]">
                      {activePkg.tripType}
                    </span>
                    <span className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1 ring-1 ring-[color:var(--glass-border)]">
                      {activePkg.transportClass}
                    </span>
                    <span className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1 ring-1 ring-[color:var(--glass-border)]">
                      {activePkg.nights === 0 ? 'No hotel needed' : `Hotel: ${activePkg.hotelTier}`}
                    </span>
                    {selectedPlace?.distanceKm != null ? (
                      <span className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1 ring-1 ring-[color:var(--glass-border)]">
                                                  {selectedPlace.distanceKm < 1 ? 'Less than 1 km' : `${Math.round(selectedPlace.distanceKm)} km`} from origin
                      </span>
                    ) : null}
                  </div>
                </div>

                <div className="grid gap-4 lg:grid-cols-2">
                  <div>
                    <div className="mb-2 text-sm font-semibold">Cost breakdown</div>
                    <CostRows cost={{ ...(activePkg.costBreakdown || {}), nights: activePkg.nights }} costRange={activePkg.costRange} />
                  </div>
                  <div>
                    <div className="mb-2 text-sm font-semibold">Weather</div>
                    {planResult.weatherAvailable && planResult.weatherInsights ? (
                      <div className="whitespace-pre-wrap rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-3 text-xs leading-relaxed text-[color:var(--text-soft)]">
                        {planResult.weatherInsights}
                      </div>
                    ) : (
                      <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-3 text-xs text-[color:var(--text-muted)]">
                        {hasDates
                          ? (planResult.weatherAvailable ? 'Weather data is not available for these dates.' : 'No live weather API is configured, so no weather data is shown.')
                          : 'No dates were selected, so no weather data is available.'}
                      </div>
                    )}
                    {activePkg.transport ? (
                      <div className="mt-3 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-3 text-xs text-[color:var(--text-soft)]">
                        <div className="font-semibold text-[color:var(--text)]">Transport</div>
                        <div className="mt-1 leading-relaxed">{activePkg.transport.summary}</div>
                      </div>
                    ) : null}
                  </div>
                </div>

                <div className="grid gap-4 lg:grid-cols-2">
                  <GoogleMapView
                    title="Google Maps (destination)"
                    query={selectedPlace?.name || planResult?.suggestedDestination || ''}
                    heightClass="h-[260px]"
                  />
                  <RouteMap
                    stops={activePkg.stops || []}
                    transport={activePkg.transport}
                    selectedHotel={activePkg.selectedHotel}
                    costBreakdown={activePkg.costBreakdown || null}
                    costRange={activePkg.costRange || null}
                    numDays={activePkg.numDays || 1}
                    heightClass="h-[260px]"
                    title="Route & pins"
                  />
                </div>

                <NearbyEssentialsSection destination={selectedPlace?.name || planResult?.suggestedDestination || ''} />

                <div>
                  <div className="mb-2 text-sm font-semibold">Day-by-day plan</div>
                  <DayPlan days={activePkg.itinerary?.days || []} />
                </div>

                {!readOnly ? (
                  <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-3">
                    <div className="text-xs text-[color:var(--text-muted)]">
                      Save this plan as a tour in My Trips.
                    </div>
                    <button
                      type="button"
                      onClick={() => onSave(activePkg)}
                      disabled={saving}
                      className="rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-5 py-2.5 text-xs font-semibold text-white shadow-md transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                      {saving ? 'Saving...' : 'Save to My Trips'}
                    </button>
                  </div>
                ) : null}
              </div>
            ) : planResult ? (
              <div className="grid gap-3">
                <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-6 text-center text-sm text-[color:var(--text-muted)]">
                  No plan options were returned for this trip. Try again or pick another place.
                </div>
                {onRetryPlan ? (
                  <div className="text-center">
                    <button
                      type="button"
                      onClick={onRetryPlan}
                      className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                    >
                      Try again
                    </button>
                  </div>
                ) : null}
              </div>
            ) : (
              <Spinner label="Loading plan..." />
            )
                      ) : (
              <div className="space-y-4">
                {mode === 'nearby' ? (
                  nearbyLoading ? (
                    <Spinner label="Finding suggested places near you..." />
                  ) : nearbyError ? (
                    <div className="grid gap-3">
                      <div className="rounded-2xl border border-red-400/25 bg-red-400/10 px-4 py-3 text-sm text-red-200">
                        {nearbyError}
                      </div>
                      {onRetryNearby ? (
                        <div>
                          <button
                            type="button"
                            onClick={onRetryNearby}
                            className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                          >
                            Try again
                          </button>
                        </div>
                      ) : null}
                    </div>
                  ) : (nearby?.items || []).length === 0 ? (
                    <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-8 text-center text-sm text-[color:var(--text-muted)]">
                      No nearby destinations found. Type a destination or choose preferences.
                    </div>
                  ) : (
                    <>
                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[color:var(--text-muted)]">
                        <span>
                          Showing {(nearby?.items || []).length} nearby destination{(nearby?.items || []).length === 1 ? '' : 's'}
                        </span>
                        <span>Sorted nearest → farthest</span>
                      </div>
                      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                        {(nearby?.items || []).map((item, idx) => (
                          <button
                            key={`${item.type}-${item.label}-${idx}`}
                            type="button"
                            onClick={() => onPickPlace(item)}
                            className="flex h-full flex-col overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] text-left transition hover:border-emerald-400/50 hover:bg-[color:var(--glass-hover)]"
                          >
                            <PlaceThumb src={item.image} alt={item.label} />
                            <div className="flex flex-1 flex-col p-3">
                              <div className="text-sm font-semibold leading-snug text-[color:var(--text)]">{item.name}</div>
                              <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">
                                {[item.upazila, item.district, item.division, item.type === 'upazila' ? 'Upazila' : 'District'].filter(Boolean).join(' • ')}
                              </div>
                              <div className="mt-2 text-[11px] text-[color:var(--text-soft)]">
                                {item.distanceKm < 1 ? 'Less than 1 km' : `${Math.round(item.distanceKm)} km`} away • about {item.travelHours} h
                                {item.dayTrip ? ' • day trip' : ''}
                              </div>
                              <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">
                                {item.recommendedDays === 1
                                  ? 'Recommended: 1 day (no hotel)'
                                  : `Recommended: ${item.recommendedDays} days`}
                              </div>
                              <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-[color:var(--text-soft)]">
                                {tiersToShow.map((tierId) => (
                                  item.budgets && item.budgets[tierId] != null ? (
                                    <span key={tierId}>
                                      <span className="text-[color:var(--text-muted)]">{TIER_LABELS[tierId]}:</span>{' '}
                                      <span className="font-semibold text-emerald-200">{fmt(item.budgets[tierId])}</span>
                                    </span>
                                  ) : null
                                ))}
                              </div>
                              <div className="mt-auto pt-3 text-[11px] font-semibold text-emerald-300">View plan →</div>
                            </div>
                          </button>
                        ))}
                      </div>
                    </>
                  )
                ) : (
              <div className="space-y-4">
              {/* Filters */}
              <div className="grid gap-3 md:grid-cols-3">
                <label className="text-[11px] font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
                  Division
                  <select
                    value={division}
                    onChange={(e) => { setDivision(e.target.value); setDistrict(''); setUpazila(''); setVisibleCount(PAGE_STEP) }}
                    className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm font-normal normal-case tracking-normal text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  >
                    <option value="">All divisions</option>
                    {divisions.map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                </label>
                <label className="text-[11px] font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
                  District
                  <select
                    value={district}
                    onChange={(e) => { setDistrict(e.target.value); setUpazila(''); setVisibleCount(PAGE_STEP) }}
                    className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm font-normal normal-case tracking-normal text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  >
                    <option value="">All districts</option>
                    {districts.map((d) => <option key={d} value={d}>{d}</option>)}
                  </select>
                </label>
                <label className="text-[11px] font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
                  Sub-district
                  <select
                    value={upazila}
                    onChange={(e) => { setUpazila(e.target.value); setVisibleCount(PAGE_STEP) }}
                    className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm font-normal normal-case tracking-normal text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                  >
                    <option value="">All sub-districts</option>
                    {upazilas.list.map((u) => <option key={u} value={u}>{u}</option>)}
                    {upazilas.hasMissing ? <option value={OTHER_UPAZILA}>Other / not listed</option> : null}
                  </select>
                </label>
              </div>

              {matchesLoading ? (
                <Spinner label="Finding matching places..." />
              ) : matchesError ? (
                <div className="grid gap-3">
                  <div className="rounded-2xl border border-red-400/25 bg-red-400/10 px-4 py-3 text-sm text-red-200">
                    {matchesError}
                  </div>
                  {onRetryMatches ? (
                    <div>
                      <button
                        type="button"
                        onClick={onRetryMatches}
                        className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                      >
                        Try again
                      </button>
                    </div>
                  ) : null}
                </div>
              ) : filtered.length === 0 ? (
                <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] px-4 py-8 text-center text-sm text-[color:var(--text-muted)]">
                  {places.length === 0
                    ? 'No places match these preferences for this origin. Try another category or origin.'
                    : 'No places match the current filters. Clear a filter and try again.'}
                </div>
              ) : (
                <>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-[color:var(--text-muted)]">
                    <span>
                      Showing {visible.length} of {filtered.length} place{filtered.length === 1 ? '' : 's'}
                      {filtered.length !== places.length ? ` (${places.length} total)` : ''}
                    </span>
                    <span>Sorted by popularity</span>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                    {visible.map((place, idx) => (
                      <button
                        key={`${place.slug || place.name}-${idx}`}
                        type="button"
                        onClick={() => onPickPlace(place)}
                        className="flex h-full flex-col overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] text-left transition hover:border-emerald-400/50 hover:bg-[color:var(--glass-hover)]"
                      >
                        <PlaceThumb src={place.image} alt={place.name} />
                        <div className="flex flex-1 flex-col p-3">
                          <div className="text-sm font-semibold leading-snug text-[color:var(--text)]">{place.name}</div>
                          <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">
                            {[place.upazila, place.district, place.division].filter(Boolean).join(' • ')}
                          </div>
                          {Array.isArray(place.tags) && place.tags.length ? (
                            <div className="mt-2 flex flex-wrap gap-1">
                              {place.tags.slice(0, 3).map((t) => (
                                <span key={t} className="rounded-full bg-[color:var(--glass-strong)] px-2 py-0.5 text-[10px] text-[color:var(--text-soft)]">
                                  {CATEGORY_LABELS[t] || t}
                                </span>
                              ))}
                            </div>
                          ) : null}
                          <div className="mt-2 text-[11px] text-[color:var(--text-soft)]">
                            {place.distanceKm < 1 ? 'Less than 1 km' : `${Math.round(place.distanceKm)} km`} away • about {place.travelHours} h
                            {place.dayTrip ? ' • day trip' : ''}
                          </div>
                          <div className="mt-0.5 text-[11px] text-[color:var(--text-muted)]">
                            {place.recommendedDays === 1
                              ? 'Recommended: 1 day (no hotel)'
                              : `Recommended: ${place.recommendedDays} days`}
                          </div>
                          <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-[color:var(--text-soft)]">
                            {tiersToShow.map((tierId) => (
                              place.budgets && place.budgets[tierId] != null ? (
                                <span key={tierId}>
                                  <span className="text-[color:var(--text-muted)]">{TIER_LABELS[tierId]}:</span>{' '}
                                  <span className="font-semibold text-emerald-200">{fmt(place.budgets[tierId])}</span>
                                </span>
                              ) : null
                            ))}
                          </div>
                          <div className="mt-auto pt-3 text-[11px] font-semibold text-emerald-300">View plan →</div>
                        </div>
                      </button>
                    ))}
                  </div>
                  {remaining > 0 ? (
                    <div className="flex justify-center">
                      <button
                        type="button"
                        onClick={() => setVisibleCount((c) => c + PAGE_STEP)}
                        className="rounded-xl bg-[color:var(--glass)] px-5 py-2 text-xs ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                      >
                        Show more ({remaining} left)
                      </button>
                    </div>
                  ) : null}
                </>
              )}
            </div>
                )}
              </div>
            )}
        </div>
      </div>
    </div>
  )
}
