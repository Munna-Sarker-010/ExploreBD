import { useEffect, useMemo, useRef, useState } from 'react'

const ROUTE_TYPE_LABEL = {
  start: 'Start / home area',
  origin_terminal: 'Bus terminal / railway station',
  destination: 'Destination',
  hotel: 'Hotel',
  spot: 'Sightseeing spot',
  dest_terminal: 'Return terminal / station',
}

const ROUTE_TYPE_COLOR = {
  start: '#34d399',
  origin_terminal: '#fbbf24',
  destination: '#fb7185',
  hotel: '#c084fc',
  spot: '#38bdf8',
  dest_terminal: '#f59e0b',
}

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v))

function fmt(v) {
  if (typeof v !== 'number' || Number.isNaN(v)) return '--'
  return `৳${Math.round(v).toLocaleString('en-IN')}`
}

function googleMapsSearch(query) {
  return 'https://www.google.com/maps/search/?api=1&query=' + encodeURIComponent(query)
}

function rangeFor(val) {
  const spread = val >= 500 ? Math.round(val * 0.12) : 60
  const lo = Math.max(0, val - spread)
  const hi = val + spread
  return [lo, hi]
}

function computeLegCosts(stops, transport, costBreakdown) {
  const L = Math.max(0, (stops?.length || 0) - 1)
  if (L === 0) return []

  const hasStopCosts = (stops || []).some((s) => s && s.costs)
  if (hasStopCosts && !costBreakdown) {
    return Array.from({ length: L }, (_, k) => {
      const s = stops[k + 1] || stops[k]
      const c = s?.costs || {}
      const transport = Number(c.transport) || 0
      const food = Number(c.food) || 0
      const other = (Number(c.other) || 0) + (Number(c.stay) || 0)
      const total = transport + food + other
      const tR = rangeFor(transport)
      const fR = rangeFor(food)
      const oR = rangeFor(other)
      return { transport, food, other, total, ranges: { transport: tR, food: fR, other: oR, total: [tR[0] + fR[0] + oR[0], tR[1] + fR[1] + oR[1]] } }
    })
  }

  const cb = costBreakdown || {}
  const foodPool = Number(cb.food) || 0
  const localPool = Number(cb.localTransport) || 0
  const actPool = Number(cb.activities) || 0
  const miscPool = Number(cb.miscellaneous) || 0
  const travelPool = Number(cb.travel) || 0
  const otherPool = localPool + actPool + miscPool

  const steps = transport?.steps || []
  const transportPerLeg = new Array(L).fill(0)

  if (L === 1) {
    transportPerLeg[0] = travelPool
  } else {
    if (steps[0]?.cost != null) transportPerLeg[0] += Number(steps[0].cost) || 0
    if (steps[1]?.cost != null) {
      const idx = L >= 2 ? 1 : 0
      transportPerLeg[Math.min(idx, L - 1)] += Number(steps[1].cost) || 0
    }
    if (steps[2]?.cost != null) {
      const idx = L >= 3 ? 2 : L - 1
      transportPerLeg[Math.min(idx, L - 1)] += Number(steps[2].cost) || 0
    }
    const assigned = transportPerLeg.reduce((a, b) => a + b, 0)
    const remaining = travelPool - assigned
    transportPerLeg[L - 1] += remaining
  }

  const foodPerLeg = foodPool / L
  const otherPerLeg = otherPool / L
  const legs = transportPerLeg.map((t) => ({
    transport: Math.round(t),
    food: Math.round(foodPerLeg),
    other: Math.round(otherPerLeg),
  }))
  let sumF = legs.reduce((a, l) => a + l.food, 0)
  let sumO = legs.reduce((a, l) => a + l.other, 0)
  if (legs.length) {
    legs[legs.length - 1].food += foodPool - sumF
    legs[legs.length - 1].other += otherPool - sumO
  }
  const sumT = legs.reduce((a, l) => a + l.transport, 0)
  if (legs.length) legs[legs.length - 1].transport += travelPool - sumT

  return legs.map((l) => {
    const total = l.transport + l.food + l.other
    const tR = rangeFor(l.transport)
    const fR = rangeFor(l.food)
    const oR = rangeFor(l.other)
    return { transport: l.transport, food: l.food, other: l.other, total, ranges: { transport: tR, food: fR, other: oR, total: [tR[0] + fR[0] + oR[0], tR[1] + fR[1] + oR[1]] } }
  })
}

function groupStopsByDay(stopsList, numDays) {
  const n = stopsList.length
  if (n === 0) return []
  const hasDay = stopsList.some((s) => typeof s?.day === 'number')
  if (hasDay) {
    const maxDay = Math.max(1, ...stopsList.map((s) => (typeof s?.day === 'number' ? s.day : 1)))
    const groups = Array.from({ length: maxDay }, () => [])
    stopsList.forEach((s, i) => {
      const d = (typeof s?.day === 'number' ? s.day : 1) - 1
      const idx = Math.min(Math.max(d, 0), maxDay - 1)
      groups[idx].push(i)
    })
    const filtered = groups.filter((g) => g.length > 0)
    return filtered.length ? filtered : [stopsList.map((_, i) => i)]
  }
  const days = Math.max(1, numDays || 1)
  const perDay = Math.ceil(n / days)
  const groups = []
  for (let d = 0; d < days; d++) {
    const slice = []
    for (let k = d * perDay; k < Math.min((d + 1) * perDay, n); k++) slice.push(k)
    if (slice.length) groups.push(slice)
  }
  return groups.length ? groups : [stopsList.map((_, i) => i)]
}

export default function RouteMap({
  stops = [],
  transport = null,
  selectedHotel = null,
  onPickDestination = null,
  heightClass = 'h-[460px]',
  title = 'Route Map',
  costBreakdown = null,
  costRange = null,
  legCosts: legCostsProp = null,
  numDays = null,
  legs: customLegs = null,
}) {
  const [expanded, setExpanded] = useState(false)
  const [view, setView] = useState({ scale: 1, x: 0, y: 0 })
  const [selected, setSelected] = useState(null) // {kind:'node'|'leg', index}
  const [detailCard, setDetailCard] = useState(null)
  const svgRef = useRef(null)
  const dragRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const stopsList = useMemo(() => (stops || []).filter((s) => s && (s.name || s.type || s.details || s.time)), [stops])
  const n = stopsList.length

  const groups = useMemo(() => groupStopsByDay(stopsList, numDays), [stopsList, numDays])

  const HSPACING = 130
  const maxGroupLen = Math.max(1, ...groups.map((g) => g.length))
  const MAP_W = Math.max(760, maxGroupLen * HSPACING + 120)
  const DAY_H = 150
  const MAP_H = Math.max(360, 80 + Math.max(1, groups.length) * DAY_H)

  const posMap = useMemo(() => {
    const m = {}
    groups.forEach((group, di) => {
      const rowWidth = (group.length - 1) * HSPACING
      const startX = (MAP_W - rowWidth) / 2
      const y = 70 + di * DAY_H
      group.forEach((gi, k) => {
        m[gi] = { x: startX + k * HSPACING, y, day: di + 1 }
      })
    })
    return m
  }, [groups])

  const generatedLegs = useMemo(() => {
    if (Array.isArray(legCostsProp) && legCostsProp.length) return legCostsProp
    return computeLegCosts(stopsList, transport, costBreakdown)
  }, [legCostsProp, stopsList, transport, costBreakdown])

  const L = Math.max(0, n - 1)

  // Unified leg data: custom exact vs generated range.
  const legData = useMemo(() => {
    return Array.from({ length: L }, (_, i) => {
      const custom = Array.isArray(customLegs) && customLegs[i]
      if (custom) {
        return {
          kind: 'custom',
          amount: Number(custom.amount) || 0,
          description: custom.description || '',
        }
      }
      const g = generatedLegs[i]
      if (g) {
        return { kind: 'generated', leg: g }
      }
      return { kind: 'generated', leg: null }
    })
  }, [L, customLegs, generatedLegs])

  // Total exact cost for custom.
  const totalExact = useMemo(() => {
    if (!Array.isArray(customLegs)) return null
    return customLegs.reduce((s, l) => s + (Number(l?.amount) || 0), 0)
  }, [customLegs])

  function nodePos(i) {
    return posMap[i] || { x: MAP_W / 2, y: 60 }
  }

  useEffect(() => {
    if (!expanded) return undefined
    const onKey = (e) => { if (e.key === 'Escape') setExpanded(false) }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [expanded])

  useEffect(() => {
    const svg = svgRef.current
    if (!svg) return undefined
    const onWheel = (e) => {
      e.preventDefault()
      const p = toSvgPoint(svg, e.clientX, e.clientY)
      if (!p) return
      const factor = e.deltaY < 0 ? 1.18 : 1 / 1.18
      zoomAt(p.x, p.y, factor)
    }
    svg.addEventListener('wheel', onWheel, { passive: false })
    return () => svg.removeEventListener('wheel', onWheel)
  }, [expanded])

  function toSvgPoint(svg, clientX, clientY) {
    try {
      const pt = svg.createSVGPoint()
      pt.x = clientX; pt.y = clientY
      const ctm = svg.getScreenCTM()
      if (!ctm) return null
      const q = pt.matrixTransform(ctm.inverse())
      return { x: q.x, y: q.y }
    } catch (e) { return null }
  }

  function zoomAt(px, py, factor) {
    setView((v) => {
      const ns = clamp(v.scale * factor, 0.3, 14)
      const ratio = ns / v.scale
      return { scale: ns, x: px - (px - v.x) * ratio, y: py - (py - v.y) * ratio }
    })
  }

  function zoomBy(factor) { zoomAt(MAP_W / 2, MAP_H / 2, factor) }
  function resetView() { setView({ scale: 1, x: 0, y: 0 }) }

  function onPointerDown(e) {
    if (e.button !== 0 && e.pointerType === 'mouse') return
    const svg = svgRef.current
    if (!svg) return
    const p = toSvgPoint(svg, e.clientX, e.clientY)
    if (!p) return
    dragRef.current = { startX: p.x, startY: p.y, vx: view.x, vy: view.y, moved: 0, target: e.target }
    try { svg.setPointerCapture(e.pointerId) } catch (err) {}
    setDragging(true)
  }

  function onPointerMove(e) {
    if (!dragRef.current) return
    const svg = svgRef.current
    if (!svg) return
    const p = toSvgPoint(svg, e.clientX, e.clientY)
    if (!p) return
    const dx = p.x - dragRef.current.startX
    const dy = p.y - dragRef.current.startY
    dragRef.current.moved = Math.max(dragRef.current.moved, Math.abs(dx) + Math.abs(dy))
    if (dragRef.current.moved > 3) {
      setView((v) => ({ ...v, x: dragRef.current.vx + dx, y: dragRef.current.vy + dy }))
    }
  }

  function onPointerUp(e) {
    const drag = dragRef.current
    dragRef.current = null
    setDragging(false)
    try { svgRef.current?.releasePointerCapture(e.pointerId) } catch (err) {}
    if (drag && drag.moved <= 3 && drag.target === svgRef.current) {
      setSelected(null)
      setDetailCard(null)
    }
  }

  function focusRoute() {
    if (n === 0) return
    let x1 = Infinity, x2 = -Infinity, y1 = Infinity, y2 = -Infinity
    for (let i = 0; i < n; i++) {
      const p = nodePos(i)
      x1 = Math.min(x1, p.x); x2 = Math.max(x2, p.x)
      y1 = Math.min(y1, p.y); y2 = Math.max(y2, p.y)
    }
    const bw = Math.max(x2 - x1, 40)
    const bh = Math.max(y2 - y1, 40)
    const pad = 60
    const scale = clamp(Math.min((MAP_W - pad * 2) / bw, (MAP_H - pad * 2) / bh), 1, 10)
    const cxm = (x1 + x2) / 2
    const cym = (y1 + y2) / 2
    setView({ scale, x: MAP_W / 2 - cxm * scale, y: MAP_H / 2 - cym * scale })
  }

  function edgePath(i) {
    const p0 = nodePos(i)
    const p1 = nodePos(i + 1)
    const dx = p1.x - p0.x
    const dy = p1.y - p0.y
    const len = Math.hypot(dx, dy) || 1
    const nx = -dy / len
    const ny = dx / len
    const curve = 26
    const c1x = p0.x + dx * 0.3 + nx * curve
    const c1y = p0.y + dy * 0.3 + ny * curve
    const c2x = p0.x + dx * 0.7 + nx * curve
    const c2y = p0.y + dy * 0.7 + ny * curve
    return `M${p0.x},${p0.y} C${c1x},${c1y} ${c2x},${c2y} ${p1.x},${p1.y}`
  }

  function openLeg(i) {
    setSelected({ kind: 'leg', index: i })
    setDetailCard({ kind: 'leg', index: i })
  }

  function openNode(i) {
    setSelected({ kind: 'node', index: i })
    setDetailCard({ kind: 'node', index: i })
  }

  // Build detail card content.
  const cardContent = useMemo(() => {
    if (!detailCard) return null
    if (detailCard.kind === 'node') {
      const p = stopsList[detailCard.index]
      if (!p) return null
      const name = p.type === 'hotel' && selectedHotel?.name ? selectedHotel.name : (p.name || p.details || '')
      const rows = []
      if (detailCard.index === 0) rows.push({ label: 'Position', value: 'Start' })
      if (p.type === 'hotel' && selectedHotel?.price) rows.push({ label: 'Hotel price', value: `৳${Math.round(selectedHotel.price).toLocaleString('en-IN')} / night` })
      const leg = detailCard.index < legData.length ? legData[detailCard.index] : null
      if (leg) {
        if (leg.kind === 'custom') rows.push({ label: 'Outgoing leg', value: fmt(leg.amount) })
        else if (leg.leg) rows.push({ label: 'Outgoing leg total', value: `${fmt(leg.leg.ranges.total[0])} – ${fmt(leg.leg.ranges.total[1])}` })
      }
      return { title: name, subtitle: ROUTE_TYPE_LABEL[p.type] || 'Route stop', badge: `${detailCard.index + 1} of ${n}`, rows, note: '', links: [{ label: 'Open in Google Maps', url: googleMapsSearch(name) }] }
    }
    if (detailCard.kind === 'leg') {
      const i = detailCard.index
      const ld = legData[i]
      if (!ld) return null
      const a = stopsList[i]
      const b = stopsList[i + 1]
      const an = a?.type === 'hotel' && selectedHotel?.name ? selectedHotel.name : (a?.name || '')
      const bn = b?.type === 'hotel' && selectedHotel?.name ? selectedHotel.name : (b?.name || '')
      if (ld.kind === 'custom') {
        return {
          title: `Leg ${i + 1}: ${an} → ${bn}`,
          subtitle: 'Expense',
          badge: `${i + 1} of ${L}`,
          rows: [
            { label: 'Amount spent', value: fmt(ld.amount) },
            { label: 'Description', value: ld.description || '—' },
          ],
          note: 'Exact amount entered for this leg.',
          links: [],
        }
      }
      const leg = ld.leg
      if (!leg) return null
      return {
        title: `Leg ${i + 1}: ${an} → ${bn}`,
        subtitle: 'Cost breakdown',
        badge: `${i + 1} of ${L}`,
        rows: [
          { label: 'Transport', value: `${fmt(leg.ranges.transport[0])} – ${fmt(leg.ranges.transport[1])} (mid ${fmt(leg.transport)})` },
          { label: 'Food', value: `${fmt(leg.ranges.food[0])} – ${fmt(leg.ranges.food[1])} (mid ${fmt(leg.food)})` },
          { label: 'Other', value: `${fmt(leg.ranges.other[0])} – ${fmt(leg.ranges.other[1])} (mid ${fmt(leg.other)})` },
          { label: 'Total', value: `${fmt(leg.ranges.total[0])} – ${fmt(leg.ranges.total[1])}` },
        ],
        note: 'Approximate range for this leg.',
        links: [],
      }
    }
    return null
  }, [detailCard, stopsList, legData, selectedHotel, n, L])

  const labelSize = 11 / Math.sqrt(view.scale)
  const nodeRadius = 9 / Math.sqrt(view.scale)

  if (n === 0) {
    return (
      <div className={expanded ? 'fixed inset-0 z-[200] flex flex-col bg-[color:var(--bg-1,#0b1220)] p-3 sm:p-5' : 'rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 backdrop-blur-xl overflow-hidden'}>
        <div className="text-sm text-[color:var(--text-muted)]">No route stops to display.</div>
      </div>
    )
  }

  return (
    <div className={expanded ? 'fixed inset-0 z-[200] flex flex-col bg-[color:var(--bg-1,#0b1220)] p-3 sm:p-5' : 'rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 backdrop-blur-xl overflow-hidden'}>
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <div className="text-sm font-semibold flex items-center gap-2">
          <span className="text-xl">🧭</span> {title}
          {totalExact != null ? (
            <span className="ml-2 rounded-full bg-emerald-500/15 px-3 py-1 text-[11px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40">
              Total: {fmt(totalExact)}
            </span>
          ) : null}
        </div>
        <div className="ml-auto flex flex-wrap items-center gap-1.5">
          <button type="button" onClick={() => zoomBy(1.35)} className="rounded-lg bg-[color:var(--glass)] px-2.5 py-1 text-xs ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]" aria-label="Zoom in">+</button>
          <button type="button" onClick={() => zoomBy(1 / 1.35)} className="rounded-lg bg-[color:var(--glass)] px-2.5 py-1 text-xs ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]" aria-label="Zoom out">−</button>
          <button type="button" onClick={focusRoute} className="rounded-lg bg-[color:var(--glass)] px-2.5 py-1 text-[11px] ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]">Focus route</button>
          <button type="button" onClick={resetView} className="rounded-lg bg-[color:var(--glass)] px-2.5 py-1 text-[11px] ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]">Reset</button>
          <button type="button" onClick={() => setExpanded((v) => !v)} className="rounded-lg bg-emerald-500/15 px-3 py-1 text-[11px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40 hover:bg-emerald-500/25">
            {expanded ? '✕ Close (Esc)' : '⛶ Maximize'}
          </button>
        </div>
      </div>

      <div className={expanded ? 'relative flex-1 min-h-0' : 'relative'}>
        <div className={(expanded ? 'h-full w-full ' : heightClass + ' w-full ') + 'relative overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1,#0b1220)] select-none'}>
          <svg
            ref={svgRef}
            viewBox={`0 0 ${MAP_W} ${MAP_H}`}
            preserveAspectRatio="xMidYMid meet"
            className={'h-full w-full touch-none ' + (dragging ? 'cursor-grabbing' : 'cursor-grab')}
            onPointerDown={onPointerDown}
            onPointerMove={onPointerMove}
            onPointerUp={onPointerUp}
            onPointerCancel={onPointerUp}
            onContextMenu={(e) => { e.preventDefault(); setSelected(null); setDetailCard(null) }}
            style={{ background: 'radial-gradient(circle at 50% 40%, rgba(16,185,129,0.10), transparent 60%), var(--bg-1, #0b1220)' }}
          >
            <defs>
              <marker id="rm-arrow-out" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                <path d="M 0 0 L 10 5 L 0 10 z" fill="#34d399" />
              </marker>
            </defs>

            <g transform={`translate(${view.x} ${view.y}) scale(${view.scale})`}>
              {/* Day headers */}
              {groups.map((group, di) => {
                const first = group[0]
                const p = nodePos(first)
                return (
                  <text key={`dayh-${di}`} x={MAP_W / 2} y={p.y - 46} textAnchor="middle" fontSize={12 / Math.sqrt(view.scale)} fontWeight="700" fill="#34d399" opacity={0.9}>
                    Day {di + 1}
                  </text>
                )
              })}

              {/* Edges with cost pills */}
              {Array.from({ length: L }, (_, i) => {
                const d = edgePath(i)
                const p0 = nodePos(i)
                const p1 = nodePos(i + 1)
                const mx = (p0.x + p1.x) / 2
                const my = (p0.y + p1.y) / 2
                const ld = legData[i]
                let pillText = ''
                if (ld.kind === 'custom') {
                  pillText = fmt(ld.amount)
                } else if (ld.leg) {
                  pillText = `${fmt(ld.leg.ranges.total[0])} – ${fmt(ld.leg.ranges.total[1])}`
                } else {
                  pillText = '৳0'
                }
                const pillW = Math.max(76, pillText.length * 6.8 + 18) / Math.sqrt(view.scale)
                const pillH = 16 / Math.sqrt(view.scale)
                return (
                  <g key={`edge-${i}`}>
                    <path
                      d={d}
                      fill="none"
                      stroke="#34d399"
                      strokeWidth={2.4 / Math.sqrt(view.scale)}
                      markerEnd="url(#rm-arrow-out)"
                      opacity={0.95}
                    />
                    <g
                      transform={`translate(${mx} ${my})`}
                      className="cursor-pointer"
                      onPointerDown={(e) => e.stopPropagation()}
                      onClick={(e) => { e.stopPropagation(); openLeg(i) }}
                    >
                      <rect
                        x={-pillW / 2}
                        y={-pillH / 2}
                        width={pillW}
                        height={pillH}
                        rx={pillH / 2}
                        fill="rgba(16,185,129,0.18)"
                        stroke="rgba(52,211,153,0.6)"
                        strokeWidth={1 / Math.sqrt(view.scale)}
                      />
                      <text
                        x={0}
                        y={4 / Math.sqrt(view.scale)}
                        textAnchor="middle"
                        fontSize={labelSize}
                        fontWeight="600"
                        fill="#a7f3d0"
                        pointerEvents="none"
                      >
                        {pillText}
                      </text>
                    </g>
                  </g>
                )
              })}

              {/* Nodes */}
              {stopsList.map((p, i) => {
                const pos = nodePos(i)
                const color = ROUTE_TYPE_COLOR[p.type] || '#38bdf8'
                const name = p.type === 'hotel' && selectedHotel?.name ? selectedHotel.name : (p.name || p.details || '')
                const isStart = i === 0
                return (
                  <g key={`node-${i}`} transform={`translate(${pos.x} ${pos.y})`} className="cursor-pointer" onPointerDown={(e) => e.stopPropagation()} onClick={(e) => { e.stopPropagation(); openNode(i) }}>
                    <circle r={nodeRadius} fill={color} stroke="#0b1220" strokeWidth={1.5 / Math.sqrt(view.scale)} />
                    <text x={0} y={-nodeRadius - 4 / Math.sqrt(view.scale)} textAnchor="middle" fontSize={labelSize} fontWeight="600" fill="#e2e8f0" pointerEvents="none">
                      {isStart ? 'Start' : name.length > 16 ? name.slice(0, 14) + '…' : name}
                    </text>
                    <text x={0} y={nodeRadius + 12 / Math.sqrt(view.scale)} textAnchor="middle" fontSize={labelSize * 0.85} fill="#94a3b8" pointerEvents="none">
                      {i + 1}
                    </text>
                  </g>
                )
              })}
            </g>
          </svg>
        </div>
      </div>

      {/* Breakdown card */}
      {cardContent ? (
        <div className="mt-3 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 text-xs">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="text-sm font-bold text-[color:var(--text)]">{cardContent.title}</div>
              <div className="text-[11px] text-[color:var(--text-muted)]">{cardContent.subtitle} • {cardContent.badge}</div>
            </div>
            <button type="button" onClick={() => { setSelected(null); setDetailCard(null) }} className="rounded-lg bg-[color:var(--glass)] px-2 py-1 text-xs ring-1 ring-[color:var(--glass-border)] hover:bg-[color:var(--glass-hover)]">Close</button>
          </div>
          <div className="mt-3 space-y-2">
            {cardContent.rows.map((r, idx) => (
              <div key={idx} className="flex items-center justify-between gap-3 rounded-xl bg-[color:var(--glass-strong)] px-3 py-2 ring-1 ring-[color:var(--glass-border)]">
                <span className="text-[color:var(--text-soft)]">{r.label}</span>
                <span className="text-right font-semibold text-[color:var(--text)]">{r.value}</span>
              </div>
            ))}
          </div>
          {cardContent.note ? <div className="mt-2 text-[10px] text-[color:var(--text-muted)]">{cardContent.note}</div> : null}
          {cardContent.links?.length ? (
            <div className="mt-3 flex flex-wrap gap-2">
              {cardContent.links.map((l, idx) => (
                <a key={idx} href={l.url} target="_blank" rel="noreferrer" className="rounded-lg bg-emerald-500/15 px-3 py-1.5 text-[11px] font-semibold text-emerald-200 ring-1 ring-emerald-400/40 hover:bg-emerald-500/25">{l.label} ↗</a>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}