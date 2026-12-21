import { useEffect, useMemo, useRef, useState } from 'react'
import toast from 'react-hot-toast'
import { useNavigate, useLocation } from 'react-router-dom'
import { createApiClient } from '../lib/apiClient.js'
import { useAuth } from '../state/auth/AuthProvider.jsx'
import { useTrip } from '../state/trip/TripProvider.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import TripResultsModal from '../components/trip/TripResultsModal.jsx'
import { PREFERENCE_CATEGORIES, CATEGORY_LABELS } from '../utils/bdCategories.js'

const BUDGET_TIERS = ['Cheap', 'Standard', 'Premium', 'Luxury']
const CATEGORIES = PREFERENCE_CATEGORIES.filter((c) => c !== 'all')
const inputClass =
  'mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)] disabled:cursor-not-allowed disabled:opacity-50'

function addDaysIso(start, offset) {
  if (!start) return ''
  const d = new Date(`${start}T00:00:00`)
  if (Number.isNaN(d.getTime())) return ''
  d.setDate(d.getDate() + offset)
  // Build the date from local parts. toISOString() would shift the day in UTC+ time zones.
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

function chipClass(active) {
  return (
    'rounded-xl px-3 py-2 text-xs font-semibold ring-1 transition ' +
    (active
      ? 'bg-emerald-500/15 text-emerald-100 ring-emerald-400/60'
      : 'bg-[color:var(--glass)] text-[color:var(--text-soft)] ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]')
  )
}

export default function PlanPage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, authLoading, openAuthModal } = useAuth()
  const { setGeneratedItinerary } = useTrip()

  const [form, setForm] = useState(() => ({
    origin: '',
    destination: location?.state?.destination || '',
    startDate: '',
    endDate: '',
    duration: '',
    transportMode: 'Auto',
    budgetTiers: [],
    preferences: [],
  }))

  const [wasLoggedIn, setWasLoggedIn] = useState(false)
  useEffect(() => {
    if (user) setWasLoggedIn(true)
  }, [user])

  useEffect(() => {
    if (!authLoading && !user) {
      if (wasLoggedIn) {
        navigate('/')
      } else {
        openAuthModal('signin')
      }
    }
  }, [authLoading, user, openAuthModal, navigate, wasLoggedIn])

  // Origin and destination autocomplete.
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

  useEffect(() => setOriginQuery(form.origin), [form.origin])
  useEffect(() => setDestQuery(form.destination), [form.destination])

  async function fetchAutocomplete({ query, kind }) {
    const api = createApiClient()
    const res = await api.get('/api/places/autocomplete', { params: { query, kind } })
    return res.data?.suggestions || []
  }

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

  // Close autocomplete lists on an outside click or Escape.
  useEffect(() => {
    function onDown(e) {
      if (originBoxRef.current && !originBoxRef.current.contains(e.target)) setOriginSuggestions([])
      if (destBoxRef.current && !destBoxRef.current.contains(e.target)) setDestSuggestions([])
    }
    function onKey(e) {
      if (e.key === 'Escape') {
        setOriginSuggestions([])
        setDestSuggestions([])
      }
    }
    document.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  // Matching places and floating window state.
  const [matches, setMatches] = useState(null)
  const [matchesLoading, setMatchesLoading] = useState(false)
  const [matchesError, setMatchesError] = useState(null)
  const [modalOpen, setModalOpen] = useState(false)
  const [modalMode, setModalMode] = useState('list')
  const [selectedPlace, setSelectedPlace] = useState(null)
  const [planLoading, setPlanLoading] = useState(false)
  const [planResult, setPlanResult] = useState(null)
  const [planError, setPlanError] = useState(null)
  const [pendingSave, setPendingSave] = useState(null)
  const [savingTour, setSavingTour] = useState(false)
  const [saveName, setSaveName] = useState('')

  function requestSave(pkg) {
    setPendingSave(pkg)
    const dest = selectedPlace?.name || form.destination.trim() || 'Trip'
    setSaveName(`${dest} — ${pkg.name}`)
  }
  const [listReturnMode, setListReturnMode] = useState('list')
  const matchesRequestRef = useRef(0)
  const modalModeRef = useRef(modalMode)
  modalModeRef.current = modalMode

  const prefsKey = useMemo(() => [...form.preferences].sort().join(','), [form.preferences])
  const tiersKey = useMemo(() => [...form.budgetTiers].sort().join(','), [form.budgetTiers])
  const matchKey = `${form.origin.trim()}|${prefsKey}|${tiersKey}|${form.transportMode}`
  const lastMatchKeyRef = useRef(matchKey)

  // Matches load only when the user clicks "Show Matching Places".
  // Nearby suggestions load only when the user clicks "Suggested Places".
  // Any change to the inputs drops the old results and closes the list window.
  useEffect(() => {
    if (lastMatchKeyRef.current === matchKey) return
    lastMatchKeyRef.current = matchKey
    matchesRequestRef.current += 1
    nearbyRequestRef.current += 1
    setMatches(null)
    setMatchesLoading(false)
    setMatchesError(null)
    setNearby(null)
    setNearbyLoading(false)
    setNearbyError(null)
    if (modalModeRef.current === 'list' || modalModeRef.current === 'nearby') setModalOpen(false)
  }, [matchKey])

  async function loadMatches() {
    if (!form.origin.trim() || form.preferences.length === 0) return
    const requestId = ++matchesRequestRef.current
    setMatches(null)
    setMatchesError(null)
    setMatchesLoading(true)
    setModalMode('list')
    setListReturnMode('list')
    setPlanError(null)
    setModalOpen(true)
    try {
      const api = createApiClient()
      const res = await api.post('/api/plan/matches', {
        origin: form.origin.trim(),
        preferences: form.preferences,
        budgetTiers: form.budgetTiers,
        transportMode: form.transportMode,
      })
      if (requestId !== matchesRequestRef.current) return
      setMatches(res.data)
    } catch (e) {
      if (requestId !== matchesRequestRef.current) return
      setMatches(null)
      setMatchesError(e.response?.data?.detail || 'Could not load matching places. Try again.')
    } finally {
      if (requestId === matchesRequestRef.current) setMatchesLoading(false)
    }
  }

  function closeModal() {
    // A save confirmation sits on top, so Escape and outside clicks belong to it.
    if (pendingSave) return
    setModalOpen(false)
  }

  // Nearby destinations (districts and upazilas from our 64-district data).
  // They load only on click of "Suggested Places" and open in the results modal.
  const [nearby, setNearby] = useState(null)
  const [nearbyLoading, setNearbyLoading] = useState(false)
  const [nearbyError, setNearbyError] = useState(null)
  const nearbyRequestRef = useRef(0)
  const showNearbyTrigger = Boolean(user && form.origin.trim()) && !form.destination.trim()

  async function loadNearby() {
    if (!form.origin.trim()) return
    const requestId = ++nearbyRequestRef.current
    setNearby(null)
    setNearbyError(null)
    setNearbyLoading(true)
    setModalMode('nearby')
    setListReturnMode('nearby')
    setPlanError(null)
    setModalOpen(true)
    try {
      const api = createApiClient()
      const res = await api.get('/api/plan/nearby-destinations', {
        params: {
          origin: form.origin.trim(),
          budgetTiers: form.budgetTiers.join(','),
          transportMode: form.transportMode,
        },
      })
      if (requestId !== nearbyRequestRef.current) return
      setNearby(res.data || { origin: null, items: [] })
    } catch (e) {
      if (requestId !== nearbyRequestRef.current) return
      setNearby(null)
      setNearbyError(e.response?.data?.detail || 'Could not load suggested places. Try again.')
    } finally {
      if (requestId === nearbyRequestRef.current) setNearbyLoading(false)
    }
  }

  function openNearby() {
    setModalMode('nearby')
    setListReturnMode('nearby')
    setPlanError(null)
    setModalOpen(true)
    if (!nearby && !nearbyLoading) loadNearby()
  }

  function pickNearby(item) {
    const label = item.label || item.name
    destSelectedValue.current = label
    setDestQuery(label)
    setDestSuggestions([])
    setForm((f) => ({ ...f, destination: label, preferences: [] }))
    openPlanFor({ name: label, district: '' })
  }

  function toggleTier(tier) {
    setForm((f) => ({
      ...f,
      budgetTiers: f.budgetTiers.includes(tier)
        ? f.budgetTiers.filter((t) => t !== tier)
        : [...f.budgetTiers, tier],
    }))
  }

  function togglePref(cat) {
    setForm((f) => ({
      ...f,
      preferences: f.preferences.includes(cat)
        ? f.preferences.filter((c) => c !== cat)
        : [...f.preferences, cat],
    }))
  }

  // With both origin and destination set, preferences are not needed.
  const hidePreferences = Boolean(form.origin.trim() && form.destination.trim())
  useEffect(() => {
    if (!hidePreferences) return
    setForm((f) => (f.preferences.length ? { ...f, preferences: [] } : f))
  }, [hidePreferences])

  const hasBothDates = Boolean(form.startDate && form.endDate)
  const computedDays = hasBothDates ? daysBetweenInclusive(form.startDate, form.endDate) : null
  const manualDays = !hasBothDates && form.duration ? Number(form.duration) : null
  const computedEndDate =
    form.startDate && !form.endDate && manualDays ? addDaysIso(form.startDate, manualDays - 1) : ''

  function openPlanFor(place) {
    setSelectedPlace(place)
    setModalMode('plan')
    setModalOpen(true)
    setPlanError(null)
    setPlanResult(null)
    generatePlan(place)
  }

  async function generatePlan(place) {
    if (hasBothDates ? computedDays > 30 : manualDays > 30) {
      setPlanLoading(false)
      setPlanError('A trip plan can be at most 30 days. Please shorten your dates or duration.')
      return
    }
    setPlanLoading(true)
    setPlanError(null)
    try {
      const api = createApiClient()
      const destination = place.district
        ? `${place.name}, ${place.district}`
        : place.name
      const payload = {
        fullName: user?.fullName || user?.name || '',
        origin: form.origin.trim(),
        startArea: form.origin.trim(),
        destination,
        startDate: form.startDate || '',
        endDate: form.endDate || '',
        numberOfDays: hasBothDates ? null : (manualDays || null),
        budget: 0,
        transportMode: form.transportMode,
        travelType: 'Solo',
        budgetTier: 'Auto',
        numberOfPeople: 1,
        preferences: form.preferences.join(','),
        budgetTiers: form.budgetTiers,
      }
      const res = await api.post('/api/ai/generate-plan', payload)
      const data = res.data || {}
      setPlanResult(data)
      setGeneratedItinerary({ itineraryId: data.itineraryId, itinerary: data.optimizedItinerary })
    } catch (e) {
      setPlanError(
        e.response?.data?.detail ||
        e.response?.data?.message ||
        e.message ||
        'Failed to generate the plan. Check your connection and try again.',
      )
    } finally {
      setPlanLoading(false)
    }
  }

  function onSubmit(e) {
    e.preventDefault()
    if (!form.origin.trim()) return
    if (form.destination.trim()) {
      openPlanFor({ name: form.destination.trim(), district: '' })
      return
    }
    if (form.preferences.length === 0) return
    loadMatches()
  }

  async function confirmSave() {
    const pkg = pendingSave
    setPendingSave(null)
    if (!pkg) return
    setSavingTour(true)
    try {
      const api = createApiClient()
      const hotel = pkg.selectedHotel
      const cost = pkg.costBreakdown || {}
      const stopList = pkg.stops || []
      const geos = await Promise.all(
        stopList.map(async (s) => {
          try {
            const r = await api.get('/api/geocode', { params: { q: s.name } })
            return r.data || {}
          } catch (err) {
            return {}
          }
        }),
      )
      const numDays = pkg.numDays || pkg.itinerary?.days?.length || 1
      const perDay = Math.max(1, Math.ceil(stopList.length / numDays))
      const stops = stopList.map((s, i) => {
        const costs = { transport: 0, food: 0, stay: 0, other: 0 }
        if (s.type === 'origin_terminal') costs.transport = cost.travel || 0
        if (s.type === 'destination') costs.other = (cost.localTransport || 0) + (cost.activities || 0) + (cost.miscellaneous || 0)
        if (s.type === 'hotel') costs.stay = cost.accommodation || 0
        return {
          name: s.type === 'hotel' && hotel ? hotel.name : s.name,
          lat: geos[i]?.lat ?? null,
          lng: geos[i]?.lng ?? null,
          order: i,
          type: s.type,
          day: Math.floor(i / perDay) + 1,
          costs,
        }
      })
      const destIdx = stops.findIndex((s) => s.type === 'destination')
      if (destIdx >= 0) stops[destIdx].costs.food = cost.food || 0

      const now = new Date().toISOString()
      const expenses = []
      if (cost.travel) expenses.push({ category: 'transport', amount: cost.travel, note: `${pkg.transportClass} round trip`, createdAt: now })
      if (cost.food) expenses.push({ category: 'food', amount: cost.food, note: 'Food for all days', createdAt: now })
      if (cost.accommodation) expenses.push({ category: 'stay', amount: cost.accommodation, note: `Hotel: ${hotel?.name} (${pkg.nights} night${pkg.nights > 1 ? 's' : ''})`, createdAt: now })
      if (cost.localTransport) expenses.push({ category: 'other', amount: cost.localTransport, note: 'Local transport', createdAt: now })
      if (cost.activities) expenses.push({ category: 'other', amount: cost.activities, note: 'Sightseeing & activities', createdAt: now })
      if (cost.miscellaneous) expenses.push({ category: 'other', amount: cost.miscellaneous, note: 'Miscellaneous (10%)', createdAt: now })

      const destination = selectedPlace?.name || form.destination.trim()
      const days = pkg.numDays || pkg.itinerary?.days?.length || 1
      const endDate = form.endDate || (form.startDate ? addDaysIso(form.startDate, days - 1) : '')

      const routeText = [
        pkg.transport?.title || '',
        pkg.transport?.summary || '',
        ...(pkg.transport?.steps || []).map((s, i) => `${i + 1}. ${s.title} — ${s.detail}`),
        `Round trip cost for 1 traveller: ৳${cost.travel || 0}`,
        pkg.transport?.returnPlan || '',
      ].filter(Boolean).join('\n')

      const costPredictor = [
        `Accommodation: ৳${cost.accommodation || 0}${pkg.nights === 0 ? ' (Day trip - no hotel needed)' : ` (${pkg.nights} night${pkg.nights > 1 ? 's' : ''})`}`,
        `Food: ৳${cost.food || 0}`,
        `Local Transport: ৳${cost.localTransport || 0}`,
        `Sightseeing & Activities: ৳${cost.activities || 0}`,
        `Round Trip Travel (${pkg.transportClass}): ৳${cost.travel || 0}`,
        `Miscellaneous Costs: ৳${cost.miscellaneous || 0}`,
        '',
        `Total Estimated Budget: ৳${cost.total || 0}`,
      ].join('\n')

      const aiPlan = {
        packageName: pkg.name,
        packageTier: pkg.tier,
        transportClass: pkg.transportClass,
        transportMode: pkg.transportMode,
        startArea: form.origin.trim(),
        nights: pkg.nights,
        tripType: pkg.tripType,
        hotelTier: pkg.hotelTier,
        selectedHotel: hotel,
        costBreakdown: cost,
        costRange: pkg.costRange || null,
        costPredictor,
        transportDetails: routeText,
        routes: pkg.transport ? [pkg.transport] : [],
        weatherInsights: form.startDate ? (planResult?.weatherInsights || '') : '',
        weatherAvailable: Boolean(planResult?.weatherAvailable),
        aiRecommendations: planResult?.aiRecommendations || '',
        budgetSuggestions: planResult?.budgetSuggestions || '',
        durationNote: planResult?.durationNote || '',
        recommendedDays: planResult?.recommendedDays || null,
        itineraryDays: pkg.itinerary?.days || [],
        stops: stops.map((s) => ({ name: s.name, type: s.type })),
      }

      await api.post('/api/tours', {
        name: saveName || `${destination} — ${pkg.name}`,
        origin: form.origin.trim(),
        destination,
        startArea: form.origin.trim(),
        startDate: form.startDate || '',
        endDate,
        budget: cost.total || 0,
        stops,
        expenses,
        deposited: 0,
        aiItineraryId: planResult?.itineraryId,
        aiPlan,
        packageTier: pkg.tier,
        transportMode: pkg.transportMode,
        transportClass: pkg.transportClass,
        selectedHotel: hotel,
        hotels: pkg.hotels || [],
        routes: pkg.transport ? [pkg.transport] : [],
        numberOfPeople: 1,
      })
      toast.success('Trip saved to My Trips')
      navigate('/trips')
    } catch (e) {
      toast.error('Could not save the trip. Please try again.')
    } finally {
      setSavingTour(false)
    }
  }

  const isFormValid = Boolean(
    form.origin.trim() && (form.destination.trim() || (form.preferences.length > 0 && !hidePreferences)),
  )
  const selectedTierIds = BUDGET_TIERS.filter((t) => form.budgetTiers.includes(t)).map((t) => t.toLowerCase())
  const selectedCategoryLabels = form.preferences.map((c) => CATEGORY_LABELS[c] || c)

  return (
    <main className="mx-auto max-w-6xl px-4 pb-20">
      <div className="mb-4 flex items-center gap-3">
        <button
          className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
          onClick={() => navigate('/')}
          type="button"
        > 
          ← Back
        </button>
      </div>

      {authLoading ? (
        <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-10 text-center backdrop-blur-xl">
          <h1 className="text-3xl font-extrabold">Checking your session...</h1>
          <p className="mt-3 text-sm text-[color:var(--text-muted)]">
            One moment while we verify your sign-in status.
          </p>
        </div>
      ) : !user ? (
        <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-10 text-center backdrop-blur-xl">
          <h1 className="text-3xl font-extrabold">Sign in to start planning</h1>
          <p className="mt-3 text-sm text-[color:var(--text-muted)]">
            To use the travel planning form and AI assistant, please sign in first.
          </p>
          <button
            type="button"
            className="mt-6 cursor-pointer rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-3 text-sm font-semibold text-white shadow-md transition hover:brightness-110"
            onClick={() => openAuthModal('signin')}
          >
            Sign In to Continue
          </button>
        </div>
      ) : (
        <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-5 backdrop-blur-xl sm:p-6">
          <h1 className="text-2xl font-extrabold">Travel Planning Form</h1>
          <div className="text-sm text-[color:var(--text-muted)]">
            Plan a solo trip inside Bangladesh. All prices are in ৳. Only Origin is required.
          </div>

          <form onSubmit={onSubmit} className="mt-6 grid gap-4 md:grid-cols-2">
            {/* Origin */}
            <div ref={originBoxRef} className="relative md:col-span-1">
              <label className="text-sm text-[color:var(--text-soft)]">
                Origin
                <input
                  className={inputClass}
                  value={originQuery}
                  onChange={(e) => {
                    originSelectedValue.current = null
                    setOriginQuery(e.target.value)
                    setForm((f) => ({ ...f, origin: e.target.value }))
                  }}
                  onBlur={() => setTimeout(() => setOriginSuggestions([]), 150)}
                  placeholder="Division, district or upazila"
                  required
                />
              </label>
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                Search any division, district or upazila. Example: Dhaka Division, Savar, or Amtali, Barguna.
              </div>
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
                          setForm((f) => ({ ...f, origin: desc }))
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

            {/* Destination (optional) */}
            <div ref={destBoxRef} className="relative md:col-span-1">
              <label className="text-sm text-[color:var(--text-soft)]">
                Destination (optional)
                <input
                  className={inputClass}
                  value={destQuery}
                  onChange={(e) => {
                    destSelectedValue.current = null
                    setDestQuery(e.target.value)
                    setForm((f) => ({ ...f, destination: e.target.value }))
                  }}
                  onBlur={() => setTimeout(() => setDestSuggestions([]), 150)}
                  placeholder="Type a destination, or pick a nearby idea"
                />
              </label>
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                Leave empty and pick preferences, then click Show Matching Places. We show every matching place near you, nearest first.
              </div>
              {showNearbyTrigger ? (
                <button
                  type="button"
                  onClick={openNearby}
                  className="mt-2 inline-flex items-center gap-1.5 rounded-xl bg-[color:var(--glass)] px-3 py-1.5 text-xs font-semibold text-[color:var(--text-soft)] ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                >
                  <span aria-hidden="true">📍</span>
                  Suggested Places
                </button>
              ) : null}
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
                          setForm((f) => ({ ...f, destination: desc }))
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

            {/* Dates */}
            <label className="text-sm text-[color:var(--text-soft)]">
              Start Date (optional)
              <input
                className={inputClass}
                type="date"
                value={form.startDate}
                onChange={(e) => {
                  const value = e.target.value
                  setForm((f) => ({ ...f, startDate: value, endDate: value ? f.endDate : '' }))
                }}
                min={new Date().toISOString().split('T')[0]}
              />
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                Add a start date to get a weather forecast for your trip.
              </div>
            </label>

            <label className="text-sm text-[color:var(--text-soft)]">
              End Date (optional)
              <input
                className={inputClass}
                type="date"
                value={form.endDate}
                disabled={!form.startDate}
                onChange={(e) => {
                  const value = e.target.value
                  if (value && form.startDate && value < form.startDate) return
                  setForm((f) => ({ ...f, endDate: value }))
                }}
                min={form.startDate || new Date().toISOString().split('T')[0]}
              />
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                {!form.startDate
                  ? 'Set a start date first.'
                  : hasBothDates
                    ? `Trip length: ${computedDays} day${computedDays === 1 ? '' : 's'} (from your dates).`
                    : 'Optional. Leave empty to use your days below.'}
              </div>
            </label>

            {/* Duration */}
            <label className="text-sm text-[color:var(--text-soft)]">
              Duration in days (optional)
              <input
                className={inputClass}
                type="number"
                value={hasBothDates ? (computedDays ?? '') : form.duration}
                disabled={hasBothDates}
                onChange={(e) => {
                  const raw = e.target.value
                  if (raw === '') {
                    setForm((f) => ({ ...f, duration: '' }))
                    return
                  }
                  const n = Math.max(1, Math.min(30, Math.floor(Number(raw) || 1)))
                  setForm((f) => ({ ...f, duration: String(n) }))
                }}
                min={1}
                max={30}
                placeholder="Auto (recommended)"
              />
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                {hasBothDates
                  ? computedDays && computedDays > 30
                    ? `Trip length: ${computedDays} days. The maximum for a plan is 30 days.`
                    : 'Days come from your start and end dates.'
                  : computedEndDate
                    ? `Your trip ends on ${new Date(`${computedEndDate}T00:00:00`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })}.`
                    : 'Leave empty and we recommend the best length for your trip.'}
              </div>
            </label>

            {/* Transport */}
            <label className="text-sm text-[color:var(--text-soft)]">
              Transport Mode
              <select
                className={inputClass}
                value={form.transportMode}
                onChange={(e) => setForm((f) => ({ ...f, transportMode: e.target.value }))}
              >
                <option value="Auto">Auto (suggested by budget)</option>
                <option value="Flight">Flight</option>
                <option value="Train">Train</option>
                <option value="Bus">Bus</option>
              </select>
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                Leave on Auto. Each budget tier then picks its own transport.
              </div>
            </label>

            {/* Budget tiers */}
            <div className="md:col-span-2">
              <div className="text-sm text-[color:var(--text-soft)]">Budget tiers (choose one or more)</div>
              <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {BUDGET_TIERS.map((tier) => (
                  <button
                    key={tier}
                    type="button"
                    onClick={() => toggleTier(tier)}
                    className={chipClass(form.budgetTiers.includes(tier))}
                  >
                    {tier}
                  </button>
                ))}
              </div>
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                {form.budgetTiers.length === 0
                  ? 'No tier selected: cards show all four tiers, and the plan view has tabs for all four.'
                  : form.budgetTiers.length === 1
                    ? `Only the ${form.budgetTiers[0]} estimate is shown.`
                    : `Compare only: ${form.budgetTiers.join(', ')}.`}
              </div>
            </div>

            {/* Preferences (not needed when a destination is set) */}
            {!hidePreferences ? (
            <div className="md:col-span-2">
              <div className="text-sm text-[color:var(--text-soft)]">Preferences (choose one or more)</div>
              <div className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
                {CATEGORIES.map((cat) => (
                  <button
                    key={cat}
                    type="button"
                    onClick={() => togglePref(cat)}
                    className={chipClass(form.preferences.includes(cat))}
                  >
                    {CATEGORY_LABELS[cat] || cat}
                  </button>
                ))}
              </div>
              <div className="mt-1 text-[11px] text-[color:var(--text-muted)]">
                Select one or more. Results include every place that has any selected category.
              </div>
            </div>
            ) : null}

            <div className="md:col-span-2">
              <button
                className="w-full rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-3 text-sm font-semibold text-white shadow-md transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
                disabled={!isFormValid}
                type="submit"
              >
                {form.destination.trim() ? 'Generate Plan' : 'Show Matching Places'}
              </button>
              {!form.destination.trim() ? (
                <div className="mt-1 text-center text-[11px] text-[color:var(--text-muted)]">
                  {!form.origin.trim()
                    ? 'Choose an origin first.'
                    : form.preferences.length === 0
                      ? 'Pick at least one preference to see matching places.'
                      : 'Matching places load only when you click the button.'}
                </div>
              ) : null}
            </div>
          </form>
        </div>
      )}

      <TripResultsModal
        open={modalOpen}
        onClose={closeModal}
        matches={matches}
        matchesLoading={matchesLoading}
        matchesError={matchesError}
        originLabel={form.origin.trim()}
        selectedCategories={selectedCategoryLabels}
        selectedTierIds={selectedTierIds}
        mode={modalMode}
        listKind={listReturnMode}
        nearby={nearby}
        nearbyLoading={nearbyLoading}
        nearbyError={nearbyError}
        onRetryNearby={loadNearby}
        selectedPlace={selectedPlace}
        onPickPlace={modalMode === 'nearby' ? pickNearby : openPlanFor}
        onBackToList={() => { setModalMode(listReturnMode); setPlanError(null) }}
        planLoading={planLoading}
        planResult={planResult}
        planError={planError}
        hasDates={Boolean(form.startDate)}
        onSave={requestSave}
        saving={savingTour}
        onRetryPlan={selectedPlace ? () => generatePlan(selectedPlace) : null}
        onRetryMatches={loadMatches}
      />

      {pendingSave ? (
        <div className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setPendingSave(null) }}>
          <div className="w-full max-w-sm rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-[color:var(--text)]">Save this plan?</h3>
            <p className="mt-2 text-sm text-[color:var(--text-soft)]">Give your trip a name. This plan will be added to My Trips.</p>
            <input
              className="mt-4 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] ring-1 ring-[color:var(--glass-border)]"
              value={saveName}
              onChange={(e) => setSaveName(e.target.value)}
              placeholder="Trip name"
            />
            <div className="mt-5 flex justify-end gap-2">
              <button onClick={() => setPendingSave(null)} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]" type="button">Cancel</button>
              <button onClick={confirmSave} disabled={savingTour} className="rounded-xl bg-emerald-500 px-4 py-2 text-sm font-semibold text-white hover:bg-emerald-600 disabled:opacity-60" type="button">{savingTour ? 'Saving...' : 'Save trip'}</button>
            </div>
          </div>
        </div>
      ) : null}
    </main>
  )
}
