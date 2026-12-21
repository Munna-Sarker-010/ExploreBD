import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { useNavigate, useParams } from 'react-router-dom'
import { createApiClient } from '../lib/apiClient.js'
import { useAuth } from '../state/auth/AuthProvider.jsx'
import ConfirmDialog from '../components/ConfirmDialog.jsx'
import RouteMap from '../components/RouteMap.jsx'
import NearbyEssentialsSection from '../components/trip/NearbyEssentialsSection.jsx'
import GoogleMapView from '../components/GoogleMapView.jsx'

export default function TourDashboard() {
  const navigate = useNavigate()
  const params = useParams()
  const { user, authLoading, openAuthModal } = useAuth()
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [weatherData, setWeatherData] = useState(null)
  const [weatherLoading, setWeatherLoading] = useState(false)

  const [confirmOpen, setConfirmOpen] = useState(false)
  const [confirmTitle, setConfirmTitle] = useState('Confirm')
  const [confirmMessage, setConfirmMessage] = useState('')
  const [pendingAction, setPendingAction] = useState(null)

  // leg expense popups
  const [legExpenseOpen, setLegExpenseOpen] = useState(false)
  const [legExpenseForm, setLegExpenseForm] = useState({ title: '', amount: '' })
  const [editingLegExpense, setEditingLegExpense] = useState(null)
  const [legExpenseListOpen, setLegExpenseListOpen] = useState(false)
  const [legExpenseListLegIdx, setLegExpenseListLegIdx] = useState(null)

  // node expense popups
  const [nodeExpenseOpen, setNodeExpenseOpen] = useState(false)
  const [nodeExpenseForm, setNodeExpenseForm] = useState({ title: '', amount: '' })
  const [editingNodeExpense, setEditingNodeExpense] = useState(null)
  const [quickInputs, setQuickInputs] = useState({})

  useEffect(() => {
    if (authLoading) return
    if (!user) { openAuthModal('signin'); return }
    if (!params?.id) { navigate('/trips/custom'); return }
    loadTour(params.id)
  }, [authLoading, user, params?.id])

  async function loadTour(id) {
    setLoading(true)
    try {
      const api = createApiClient()
      const res = await api.get(`/api/tours/${id}`)
      setDetail(res.data)
    } catch (e) {
      toast.error('Failed to load trip')
      navigate('/trips/custom')
    } finally {
      setLoading(false)
    }
  }

  async function loadWeather() {
    if (!detail) return
    if (!detail.startDate || !detail.endDate) {
      setWeatherData({ available: false, text: 'Select start and end dates first to load live weather.' })
      return
    }
    const loc = detail.destination || detail.origin
    if (!loc) return
    setWeatherLoading(true)
    try {
      const api = createApiClient()
      const res = await api.get('/api/weather', { params: { location: loc } })
      setWeatherData(res.data)
    } catch (e) {
      setWeatherData({ available: false, text: '' })
    } finally {
      setWeatherLoading(false)
    }
  }

  function askConfirm(title, message, action) {
    setConfirmTitle(title)
    setConfirmMessage(message)
    setPendingAction(() => action)
    setConfirmOpen(true)
  }

  // day management
  function addDay() {
    setDetail((d) => ({
      ...d,
      days: [...(d.days || []), { title: `Day ${(d.days || []).length + 1}` }],
    }))
  }

  function askDeleteDay(i) {
    askConfirm('Delete day', 'Delete this day and all its nodes and expenses?', () => {
      setDetail((d) => {
        const dayNum = i + 1
        const oldStops = d.stops || []
        const surviving = oldStops.map((s, idx) => ({ s, idx })).filter(({ s }) => (s.day || 1) !== dayNum)
        const newStops = surviving.map(({ s }) => {
          const day = s.day || 1
          return { ...s, day: day > dayNum ? day - 1 : day }
        }).map((s, k) => ({ ...s, order: k }))
        const oldLegs = d.legs || []
        const newLegs = []
        for (let k = 0; k < newStops.length - 1; k++) {
          const origA = surviving[k].idx
          const origB = surviving[k + 1].idx
          const oldLeg = oldLegs.find((l) => l.from === origA && l.to === origB)
          if (oldLeg) {
            const expenses = oldLeg.expenses || []
            newLegs.push({
              from: k,
              to: k + 1,
              amount: expenses.length ? expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0) : (oldLeg.amount || 0),
              description: oldLeg.description || '',
              expenses,
            })
          } else {
            newLegs.push({ from: k, to: k + 1, amount: 0, description: '', expenses: [] })
          }
        }
        const newDays = (d.days || []).filter((_, idx) => idx !== i)
        const newExpenses = (d.expenses || []).filter((e) => (e.day || 0) !== dayNum).map((e) => {
          const day = e.day || 0
          return day > dayNum ? { ...e, day: day - 1 } : e
        })
        return { ...d, days: newDays, stops: newStops, legs: newLegs, expenses: newExpenses }
      })
    })
  }

  // node management
  function addNode(dayNum) {
    setDetail((d) => {
      const oldStops = d.stops || []
      const oldLegs = d.legs || []
      const stops = [...oldStops]
      let lastSame = -1
      for (let i = 0; i < stops.length; i++) if ((stops[i].day || 1) === dayNum) lastSame = i
      let insertAt = stops.length
      if (lastSame >= 0) insertAt = lastSame + 1
      else {
        for (let i = 0; i < stops.length; i++) if ((stops[i].day || 1) > dayNum) { insertAt = i; break }
      }
      stops.splice(insertAt, 0, { time: '', details: '', day: dayNum, expenses: [], type: 'spot', name: '' })
      const oldIdxOf = stops.map((_, ni) => (ni === insertAt ? -1 : (ni < insertAt ? ni : ni - 1)))
      const newLegs = []
      for (let i = 0; i < stops.length - 1; i++) {
        const a = oldIdxOf[i]
        const b = oldIdxOf[i + 1]
        if (a !== -1 && b !== -1 && b === a + 1 && oldLegs[a]) {
          const ol = oldLegs[a]
          const expenses = ol.expenses || []
          newLegs.push({
            from: i,
            to: i + 1,
            amount: expenses.length ? expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0) : (ol.amount || 0),
            description: ol.description || '',
            expenses,
          })
        } else {
          newLegs.push({ from: i, to: i + 1, amount: 0, description: '', expenses: [] })
        }
      }
      return { ...d, stops, legs: newLegs }
    })
  }

  function askDeleteNode(idx) {
    askConfirm('Remove node', 'Remove this node? Its leg expenses will be removed.', () => {
      setDetail((d) => {
        const stops = (d.stops || []).filter((_, i) => i !== idx).map((s, i) => ({ ...s, order: i }))
        const oldLegs = d.legs || []
        const newLegs = []
        for (let i = 0; i < Math.max(0, stops.length - 1); i++) {
          let expenses = []
          let amount = 0
          let description = ''
          if (i < idx - 1) {
            const l = oldLegs[i]
            if (l) { expenses = l.expenses || []; amount = l.amount; description = l.description }
          } else if (i >= idx) {
            const l = oldLegs[i + 1]
            if (l) { expenses = l.expenses || []; amount = l.amount; description = l.description }
          }
          if (expenses && expenses.length) amount = expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0)
          newLegs.push({ from: i, to: i + 1, amount, description, expenses })
        }
        return { ...d, stops, legs: newLegs }
      })
    })
  }

  function updateNodeField(idx, field, value) {
    setDetail((d) => {
      const stops = [...(d.stops || [])]
      if (!stops[idx]) return d
      stops[idx] = { ...stops[idx], [field]: value }
      return { ...d, stops }
    })
  }

  function updateDayTitle(i, value) {
    setDetail((d) => {
      const days = [...(d.days || [])]
      days[i] = { ...days[i], title: value }
      return { ...d, days }
    })
  }

  function updateLegField(i, field, value) {
    setDetail((d) => {
      const legs = [...(d.legs || [])]
      if (!legs[i]) return d
      legs[i] = { ...legs[i], [field]: value }
      return { ...d, legs }
    })
  }
  function setQuickInput(legIdx, field, value) {
    setQuickInputs((q) => ({ ...q, [legIdx]: { ...(q[legIdx] || { detail: '', amount: '' }), [field]: value } }))
  }
  function quickAddExpense(legIdx) {
    const qi = quickInputs[legIdx] || { detail: '', amount: '' }
    const amt = Number(qi.amount) || 0
    const title = (qi.detail || '').trim()
    if (!title && amt <= 0) return
    setDetail((d) => {
      const legs = [...(d.legs || [])]
      if (!legs[legIdx]) return d
      const expenses = [...(legs[legIdx].expenses || [])]
      expenses.push({ title: title || 'Expense', amount: amt, note: title || 'Expense', createdAt: new Date().toISOString() })
      legs[legIdx] = { ...legs[legIdx], expenses, amount: expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0) }
      return { ...d, legs }
    })
    setQuickInputs((q) => ({ ...q, [legIdx]: { detail: '', amount: '' } }))
  }

  // leg expense popups
  function openAddLegExpense(legIdx, idx) {
    setEditingLegExpense({ legIdx, idx })
    const ex = idx === null ? {} : ((detail?.legs?.[legIdx]?.expenses) || [])[idx] || {}
    setLegExpenseForm({ title: ex.title || ex.note || '', amount: ex.amount || '' })
    setLegExpenseOpen(true)
  }
  function saveLegExpense() {
    const amt = Number(legExpenseForm.amount) || 0
    const title = legExpenseForm.title.trim()
    if (!title && amt <= 0) { setLegExpenseOpen(false); return }
    setDetail((d) => {
      const legs = [...(d.legs || [])]
      const li = editingLegExpense?.legIdx
      if (li === null || li === undefined || !legs[li]) return d
      const expenses = [...(legs[li].expenses || [])]
      const entry = { title, amount: amt, note: title, createdAt: new Date().toISOString() }
      const idx = editingLegExpense.idx
      if (idx === null) expenses.push(entry)
      else expenses[idx] = { ...expenses[idx], ...entry }
      legs[li] = { ...legs[li], expenses, amount: expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0) }
      return { ...d, legs }
    })
    setLegExpenseOpen(false)
  }
  function deleteLegExpense(legIdx, idx) {
    if (!window.confirm('Delete this expense?')) return
    setDetail((d) => {
      const legs = [...(d.legs || [])]
      if (!legs[legIdx]) return d
      const expenses = (legs[legIdx].expenses || []).filter((_, j) => j !== idx)
      legs[legIdx] = { ...legs[legIdx], expenses, amount: expenses.reduce((s, e) => s + (Number(e.amount) || 0), 0) }
      return { ...d, legs }
    })
  }
  function openLegExpenseList(legIdx) {
    setLegExpenseListLegIdx(legIdx)
    setLegExpenseListOpen(true)
  }

  // node expense popups
  function openAddNodeExpense(stopIdx, idx) {
    setEditingNodeExpense({ stopIdx, idx })
    const ex = idx === null ? {} : ((detail?.stops?.[stopIdx]?.expenses) || [])[idx] || {}
    setNodeExpenseForm({ title: ex.title || ex.note || '', amount: ex.amount || '' })
    setNodeExpenseOpen(true)
  }
  function saveNodeExpense() {
    const amt = Number(nodeExpenseForm.amount) || 0
    const title = nodeExpenseForm.title.trim()
    if (!title && amt <= 0) { setNodeExpenseOpen(false); return }
    setDetail((d) => {
      const stops = [...(d.stops || [])]
      const si = editingNodeExpense?.stopIdx
      if (si === null || si === undefined || !stops[si]) return d
      const expenses = [...(stops[si].expenses || [])]
      const entry = { title, amount: amt, note: title, createdAt: new Date().toISOString() }
      const idx = editingNodeExpense.idx
      if (idx === null) expenses.push(entry)
      else expenses[idx] = { ...expenses[idx], ...entry }
      stops[si] = { ...stops[si], expenses }
      return { ...d, stops }
    })
    setNodeExpenseOpen(false)
  }
  function deleteNodeExpense(stopIdx, idx) {
    if (!window.confirm('Delete this expense?')) return
    setDetail((d) => {
      const stops = [...(d.stops || [])]
      if (!stops[stopIdx]) return d
      const expenses = (stops[stopIdx].expenses || []).filter((_, j) => j !== idx)
      stops[stopIdx] = { ...stops[stopIdx], expenses }
      return { ...d, stops }
    })
  }

  async function saveDetail() {
    if (!detail) return
    if (!window.confirm('Save changes?')) return
    setSaving(true)
    try {
      const api = createApiClient()
      await api.put(`/api/tours/${detail.tourId}`, {
        name: detail.name,
        origin: detail.origin,
        destination: detail.destination,
        startDate: detail.startDate,
        endDate: detail.endDate,
        budget: detail.budget,
        transportMode: detail.transportMode,
        stops: detail.stops,
        legs: detail.legs,
        expenses: detail.expenses,
        deposited: detail.deposited,
        days: detail.days,
      })
      toast.success('Saved')
    } catch (e) {
      toast.error('Save failed')
    } finally {
      setSaving(false)
    }
  }

  if (authLoading || loading) return <div className="p-6 text-center">Loading...</div>
  if (!user) return <div className="p-6 text-center">Please sign in.</div>
  if (!detail) return <div className="p-6 text-center">No trip selected.</div>

  const stops = detail.stops || []
  const legs = detail.legs || []
  const days = detail.days || []
  const totalCost = legs.reduce((s, l) => s + (Number(l.amount) || 0), 0)
  const numDays = (() => {
    if (detail.startDate && detail.endDate) {
      const a = new Date(`${detail.startDate}T00:00:00`)
      const b = new Date(`${detail.endDate}T00:00:00`)
      if (!isNaN(a) && !isNaN(b)) {
        const diff = Math.round((b - a) / 86400000) + 1
        if (diff >= 1) return diff
      }
    }
    return days.length || null
  })()

  // group nodes by day for rendering
  const dayGroups = days.map((day, di) => {
    const dayNum = di + 1
    const nodes = stops.map((s, idx) => ({ s, idx })).filter(({ s }) => (s.day || 1) === dayNum)
    return { day, dayNum, nodes }
  })

  return (
    <main className="mx-auto max-w-6xl px-4 pb-20">
      <div className="mb-4 flex items-center gap-3">
        <button
          className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)]"
          onClick={() => navigate('/trips/custom')}
          type="button"
        >
          ← Back
        </button>
        <div className="flex-1">
          <input
            className="text-lg font-bold bg-transparent outline-none w-full"
            value={detail.name || ''}
            onChange={(e) => setDetail({ ...detail, name: e.target.value })}
          />
        </div>
        <button
          onClick={saveDetail}
          disabled={saving}
          className="rounded-xl bg-emerald-500 px-4 py-2 text-xs font-semibold text-white"
          type="button"
        >
          {saving ? 'Saving...' : 'Save'}
        </button>
      </div>

      <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] shadow-2xl overflow-hidden">
        {/* Trip details */}
        <div className="p-4 sm:p-5 border-b border-[color:var(--glass-border)]">
          <div className="text-sm font-semibold mb-3">Trip details</div>
          <div className="grid gap-3 md:grid-cols-2">
            <label className="text-xs text-[color:var(--text-soft)]">
              Origin
              <input
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={detail.origin || ''}
                onChange={(e) => setDetail({ ...detail, origin: e.target.value })}
              />
            </label>
            <label className="text-xs text-[color:var(--text-soft)]">
              Destination
              <input
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={detail.destination || ''}
                onChange={(e) => setDetail({ ...detail, destination: e.target.value })}
              />
            </label>
            <label className="text-xs text-[color:var(--text-soft)]">
              Start Date
              <input
                type="date"
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={detail.startDate || ''}
                onChange={(e) => setDetail({ ...detail, startDate: e.target.value })}
              />
            </label>
            <label className="text-xs text-[color:var(--text-soft)]">
              End Date
              <input
                type="date"
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={detail.endDate || ''}
                onChange={(e) => setDetail({ ...detail, endDate: e.target.value })}
              />
            </label>
            <label className="text-xs text-[color:var(--text-soft)]">
              Duration (days)
              <input
                type="number"
                min={1}
                max={30}
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={numDays || ''}
                onChange={(e) => {
                  const n = Math.max(1, Math.min(30, Math.floor(Number(e.target.value) || 1)))
                  if (detail.startDate) {
                    const dt = new Date(`${detail.startDate}T00:00:00`)
                    dt.setDate(dt.getDate() + n - 1)
                    const y = dt.getFullYear()
                    const m = String(dt.getMonth() + 1).padStart(2, '0')
                    const dd = String(dt.getDate()).padStart(2, '0')
                    setDetail({ ...detail, endDate: `${y}-${m}-${dd}` })
                  } else {
                    const cur = detail.days || []
                    const nextDays = n >= cur.length
                      ? [...cur, ...Array.from({ length: n - cur.length }, (_, k) => ({ title: `Day ${cur.length + k + 1}` }))]
                      : cur.slice(0, n)
                    setDetail({ ...detail, days: nextDays })
                  }
                }}
              />
            </label>
            <label className="text-xs text-[color:var(--text-soft)]">
              Transport Mode
              <select
                className="mt-1 w-full rounded-xl bg-[color:var(--glass)] px-3 py-2 text-sm text-[color:var(--text)] outline-none ring-1 ring-[color:var(--glass-border)]"
                value={detail.transportMode || 'Auto'}
                onChange={(e) => setDetail({ ...detail, transportMode: e.target.value })}
              >
                <option value="Auto">Auto</option>
                <option value="Flight">Flight</option>
                <option value="Train">Train</option>
                <option value="Bus">Bus</option>
              </select>
            </label>
          </div>
        </div>

        {/* Weather */}
        <div className="p-4 sm:p-5 border-b border-[color:var(--glass-border)]">
          <div className="flex items-center justify-between mb-2">
            <div className="text-sm font-semibold">Weather</div>
            <button
              onClick={loadWeather}
              disabled={weatherLoading}
              className="rounded-xl bg-[color:var(--glass)] px-3 py-1 text-xs ring-1 ring-[color:var(--glass-border)]"
              type="button"
            >
              {weatherLoading ? 'Loading...' : 'Load weather'}
            </button>
          </div>
          <div className="text-xs text-[color:var(--text-soft)]">
            {!detail.startDate || !detail.endDate
              ? 'No dates were selected, so no weather data is available.'
              : weatherData
                ? (weatherData.available && weatherData.text
                    ? weatherData.text
                    : (weatherData.text || 'No live weather API is configured, so no weather data is shown.'))
                : 'Click to load live weather for your selected dates.'}
          </div>
        </div>

        {/* Maps */}
        <div className="p-4 sm:p-5 border-b border-[color:var(--glass-border)]">
          <div className="grid gap-4 lg:grid-cols-2">
            <GoogleMapView
              title="Google Maps (destination)"
              query={detail.destination || detail.origin || ''}
              heightClass="h-[260px]"
            />
            <RouteMap
              stops={stops}
              transport={null}
              selectedHotel={detail.selectedHotel || null}
              costBreakdown={null}
              costRange={null}
              legs={legs}
              numDays={numDays}
              heightClass="h-[260px]"
              title="Route & pins"
            />
          </div>
        </div>

        {/* Nearby essentials */}
        <div className="p-4 sm:p-5 border-b border-[color:var(--glass-border)]">
          <NearbyEssentialsSection destination={detail.destination || ''} />
        </div>

        {/* Day-by-day editor */}
        <div className="p-4 sm:p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="text-sm font-semibold">Day-by-day plan</div>
            <button onClick={addDay} className="text-xs text-emerald-300 hover:underline" type="button">+ Add day</button>
          </div>
          <div className="space-y-4">
            {dayGroups.length === 0 ? (
              <div className="text-xs text-[color:var(--text-muted)]">No days yet. Add a day.</div>
            ) : null}
            {dayGroups.map(({ day, dayNum, nodes }) => (
              <div key={dayNum} className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-3">
                <div className="flex items-center gap-2 mb-2">
                  <input
                    className="text-sm font-semibold bg-transparent outline-none flex-1"
                    value={day.title || ''}
                    onChange={(e) => updateDayTitle(dayNum - 1, e.target.value)}
                  />
                  <button onClick={() => askDeleteDay(dayNum - 1)} className="text-xs text-red-300" type="button">Delete day</button>
                  <button onClick={() => addNode(dayNum)} className="text-xs text-emerald-300" type="button">+ Add node</button>
                </div>
                <div className="space-y-1">
                  {nodes.length === 0 ? (
                    <div className="text-xs text-[color:var(--text-muted)]">No nodes yet. Add a node.</div>
                  ) : null}
                  {nodes.map(({ s, idx }, ni) => (
                    <div key={idx} className="space-y-1">
                      {/* thin node row */}
                      <div className="flex items-center gap-2 rounded-lg border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] px-2 py-1">
                        <span className="text-[10px] text-[color:var(--text-muted)] shrink-0 w-10">N{ni + 1}</span>
                        <input
                          type="time"
                          className="w-20 rounded bg-[color:var(--glass)] px-1 py-0.5 text-xs ring-1 ring-[color:var(--glass-border)]"
                          value={s.time || ''}
                          onChange={(e) => updateNodeField(idx, 'time', e.target.value)}
                        />
                        <input
                          className="flex-1 rounded bg-[color:var(--glass)] px-2 py-0.5 text-xs ring-1 ring-[color:var(--glass-border)]"
                          placeholder="Details"
                          value={s.details || ''}
                          onChange={(e) => updateNodeField(idx, 'details', e.target.value)}
                        />
                        <button onClick={() => askDeleteNode(idx)} className="text-[10px] text-red-300 shrink-0" type="button">Remove</button>
                      </div>
                      {/* thin leg row (same day only) */}
                      {ni < nodes.length - 1 ? (() => {
                        const globalLegIdx = idx
                        const nextNode = nodes[ni + 1]
                        const sameDay = (nextNode.s.day || 1) === dayNum
                        if (!sameDay) return null
                        const leg = legs[globalLegIdx]
                        if (!leg) return null
                        const legAmount = (leg.expenses || []).reduce((s, e) => s + (Number(e.amount) || 0), 0) || leg.amount || 0
                        const qi = quickInputs[globalLegIdx] || { detail: '', amount: '' }
                        return (
                          <div className="flex items-center gap-2 rounded-lg border border-emerald-400/30 bg-emerald-500/5 px-2 py-1">
                            <button onClick={() => openLegExpenseList(globalLegIdx)} className="shrink-0 rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40" type="button">Expenses ({(leg.expenses || []).length})</button>
                            <input
                              className="flex-1 rounded bg-[color:var(--glass)] px-2 py-0.5 text-xs ring-1 ring-[color:var(--glass-border)]"
                              placeholder="Details"
                              value={qi.detail}
                              onChange={(e) => setQuickInput(globalLegIdx, 'detail', e.target.value)}
                            />
                            <input
                              type="number"
                              className="w-20 rounded bg-[color:var(--glass)] px-2 py-0.5 text-xs ring-1 ring-[color:var(--glass-border)]"
                              placeholder="Amount"
                              value={qi.amount}
                              onChange={(e) => setQuickInput(globalLegIdx, 'amount', e.target.value)}
                            />
                            <button onClick={() => quickAddExpense(globalLegIdx)} className="shrink-0 rounded bg-emerald-500/15 px-2 py-0.5 text-[10px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40" type="button">Add</button>
                            <span className="text-[10px] text-emerald-300 shrink-0">৳{Math.round(legAmount).toLocaleString('en-IN')}</span>
                          </div>
                        )
                      })() : null}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <div className="mt-3 text-sm font-semibold text-emerald-300">
            Total trip cost: ৳{Math.round(totalCost).toLocaleString('en-IN')}
          </div>
        </div>
      </div>

      {/* leg expense add/edit popup */}
      {legExpenseOpen ? (
        <div className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setLegExpenseOpen(false) }}>
          <div className="w-full max-w-sm rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-[color:var(--text)]">{editingLegExpense?.idx === null ? 'Add expense' : 'Edit expense'}</h3>
            <div className="mt-4 grid gap-3">
              <input className="rounded-xl bg-[color:var(--glass)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]" placeholder="Title" value={legExpenseForm.title} onChange={(e) => setLegExpenseForm({ ...legExpenseForm, title: e.target.value })} />
              <input type="number" className="rounded-xl bg-[color:var(--glass)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]" placeholder="Amount (৳)" value={legExpenseForm.amount} onChange={(e) => setLegExpenseForm({ ...legExpenseForm, amount: e.target.value })} />
              <div className="flex gap-2">
                <button onClick={saveLegExpense} className="rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-2 text-sm font-semibold text-white" type="button">Save</button>
                <button onClick={() => setLegExpenseOpen(false)} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)]" type="button">Cancel</button>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {/* leg expense details list popup */}
      {legExpenseListOpen ? (
        <div className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setLegExpenseListOpen(false) }}>
          <div className="w-full max-w-sm rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-[color:var(--text)]">Cost details</h3>
            <div className="mt-4 space-y-2 max-h-60 overflow-auto">
              {((legs[legExpenseListLegIdx]?.expenses) || []).length === 0 ? (
                <div className="text-xs text-[color:var(--text-muted)]">No entries yet.</div>
              ) : (
                (legs[legExpenseListLegIdx]?.expenses || []).map((ex, j) => (
                  <div key={j} className="flex items-center justify-between text-xs bg-[color:var(--glass)] rounded-lg px-2 py-1">
                    <span>{ex.title || 'Expense'}</span>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold">৳{Math.round(ex.amount || 0).toLocaleString('en-IN')}</span>
                      <button onClick={() => { setLegExpenseListOpen(false); openAddLegExpense(legExpenseListLegIdx, j) }} className="text-[10px] text-emerald-300" type="button">Edit</button>
                      <button onClick={() => deleteLegExpense(legExpenseListLegIdx, j)} className="text-[10px] text-red-300" type="button">Delete</button>
                    </div>
                  </div>
                ))
              )}
            </div>
            <div className="mt-4 flex gap-2">
              <button onClick={() => { setLegExpenseListOpen(false); openAddLegExpense(legExpenseListLegIdx, null) }} className="rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-2 text-sm font-semibold text-white" type="button">+ Add</button>
              <button onClick={() => setLegExpenseListOpen(false)} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)]" type="button">Close</button>
            </div>
          </div>
        </div>
      ) : null}

      {/* node expense add/edit popup */}
      {nodeExpenseOpen ? (
        <div className="fixed inset-0 z-[150] flex items-center justify-center bg-black/60 p-4 backdrop-blur-sm" onMouseDown={(e) => { if (e.target === e.currentTarget) setNodeExpenseOpen(false) }}>
          <div className="w-full max-w-sm rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-[color:var(--text)]">{editingNodeExpense?.idx === null ? 'Add expense' : 'Edit expense'}</h3>
            <div className="mt-4 grid gap-3">
              <input className="rounded-xl bg-[color:var(--glass)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]" placeholder="Title" value={nodeExpenseForm.title} onChange={(e) => setNodeExpenseForm({ ...nodeExpenseForm, title: e.target.value })} />
              <input type="number" className="rounded-xl bg-[color:var(--glass)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]" placeholder="Amount (৳)" value={nodeExpenseForm.amount} onChange={(e) => setNodeExpenseForm({ ...nodeExpenseForm, amount: e.target.value })} />
              <div className="flex gap-2">
                <button onClick={saveNodeExpense} className="rounded-2xl bg-gradient-to-r from-emerald-500 to-green-600 px-6 py-2 text-sm font-semibold text-white" type="button">Save</button>
                <button onClick={() => setNodeExpenseOpen(false)} className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)]" type="button">Cancel</button>
              </div>
            </div>
          </div>
        </div>
      ) : null}

      <ConfirmDialog
        open={confirmOpen}
        title={confirmTitle}
        message={confirmMessage}
        onConfirm={() => { const fn = pendingAction; setConfirmOpen(false); setPendingAction(null); if (fn) fn() }}
        onCancel={() => { setConfirmOpen(false); setPendingAction(null) }}
      />
    </main>
  )
}
