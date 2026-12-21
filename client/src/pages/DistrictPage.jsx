import { useMemo, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  MapPin,
  TrainFront,
  Bus,
  ArrowRight,
  Compass,
  Plane,
  Layers,
  Grid2x2,
} from 'lucide-react'
import bdData from '../data/bangladesh.json'
import { Photo, Credit, BackButton } from '../components/ExploreShared.jsx'
import { SearchSelect, PlaceSearchBox } from '../components/SearchSelect.jsx'
import { PREFERENCE_CATEGORIES, placeMatchesCategory, categoryLabel } from '../utils/bdCategories.js'
import { topIndex } from '../utils/bdPopularity.js'

const OTHER_UPAZILA = '__other__'
const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s)

export default function DistrictPage() {
  const { slug } = useParams()
  const navigate = useNavigate()
  const { districts, places, stations } = bdData
  const [selectedUpazila, setSelectedUpazila] = useState('all')
  const [category, setCategory] = useState('all')
  const [showAllRail, setShowAllRail] = useState(false)

  const district = useMemo(() => districts.find((d) => d.slug === slug) || null, [districts, slug])

  const placeByKey = useMemo(() => {
    const map = new Map()
    for (const p of places) map.set(`${p.district}|${p.name}`, p)
    return map
  }, [places])

  const stationsByDistrict = useMemo(() => {
    const map = new Map()
    for (const s of stations) {
      const key = `${s.district}|${s.type}`
      if (!map.has(key)) map.set(key, [])
      map.get(key).push(s)
    }
    return map
  }, [stations])

  const allPlaces = useMemo(
    () =>
      district
        ? district.places.map((name) => placeByKey.get(`${district.name}|${name}`)).filter(Boolean)
        : [],
    [district, placeByKey]
  )

  const upazilaOptions = useMemo(() => {
    if (!district) return []
    const inUpazila = (p, u) => (u === OTHER_UPAZILA ? !p.upazila : p.upazila === u)
    const opts = [
      { value: 'all', label: 'All sub-districts', meta: `${allPlaces.length} spots` },
      ...(district.upazilas || []).map((u) => ({
        value: u,
        label: u,
        meta: `${allPlaces.filter((p) => inUpazila(p, u) && placeMatchesCategory(p, category)).length} spots`,
      })),
    ]
    const otherCount = allPlaces.filter((p) => !p.upazila).length
    if (otherCount) {
      opts.push({ value: OTHER_UPAZILA, label: 'Other / not listed', meta: `${otherCount} spots` })
    }
    return opts
  }, [district, allPlaces, category])

  const categoryOptions = useMemo(
    () => PREFERENCE_CATEGORIES.map((c) => ({ value: c, label: categoryLabel(c) })),
    []
  )

  if (!district) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16">
        <BackButton />
        <div className="mt-6 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] p-6 text-center text-sm text-[color:var(--text-muted)]">
          We could not find this district.
        </div>
      </main>
    )
  }

  const shownPlaces = allPlaces
    .filter((p) => {
      const inUpazila =
        selectedUpazila === 'all'
          ? true
          : selectedUpazila === OTHER_UPAZILA
          ? !p.upazila
          : p.upazila === selectedUpazila
      return inUpazila && placeMatchesCategory(p, category)
    })
    .sort((a, b) => {
      if (category && category !== 'all') {
        const ra = topIndex(a.name, category)
        const rb = topIndex(b.name, category)
        const aTop = ra !== null
        const bTop = rb !== null
        if (aTop !== bTop) return aTop ? -1 : 1
        if (aTop && bTop && ra !== rb) return ra - rb
      }
      const pa = a.popularity ?? 0
      const pb = b.popularity ?? 0
      if (pb !== pa) return pb - pa
      return a.name.localeCompare(b.name)
    })
  const rail = stationsByDistrict.get(`${district.name}|railway_station`) || []
  const airports = stationsByDistrict.get(`${district.name}|airport`) || []
  const buses = stationsByDistrict.get(`${district.name}|bus_terminal`) || []
  const railVisible = showAllRail ? rail : rail.slice(0, 6)

  const openStation = (s) => navigate(`/explore/station/${encodeURIComponent(s.slug)}`)

  const filterLabel = [
    selectedUpazila === 'all' ? null : selectedUpazila === OTHER_UPAZILA ? 'Other / not listed' : selectedUpazila,
    category === 'all' ? null : categoryLabel(category),
  ]
    .filter(Boolean)
    .join(' · ')

  return (
    <main className="mx-auto max-w-6xl px-4 py-10 sm:py-14">
      <div className="mb-4">
        <BackButton />
      </div>

      <div className="rounded-3xl border border-emerald-400/30 bg-[color:var(--glass-strong)] p-4 sm:p-5">
        <div className="relative overflow-hidden rounded-2xl">
          <Photo src={district.image} alt={district.name} className="h-48 w-full sm:h-64" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/25 to-transparent" />
          <div className="absolute bottom-3 left-4 right-4">
            <h1 className="flex items-center gap-2 text-2xl font-extrabold text-white sm:text-3xl">
              <MapPin size={20} className="text-emerald-300" />
              {district.name}
            </h1>
            <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-white/80">
              <span className="rounded-full bg-white/10 px-2 py-0.5 font-semibold ring-1 ring-white/20">
                {district.division} Division
              </span>
              <span>{allPlaces.length} tourist spots</span>
              <span>{rail.length} railway stations</span>
              <span>{airports.length} airports</span>
              <span>{buses.length} bus terminals</span>
            </div>
          </div>
        </div>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
          <Credit item={district} />
          <button
            type="button"
            onClick={() => navigate('/plan', { state: { destination: `${district.name}, Bangladesh` } })}
            className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2 text-xs font-semibold text-white shadow-md transition hover:brightness-110"
          >
            Plan a trip <ArrowRight size={14} />
          </button>
        </div>
        <p className="mt-3 text-sm leading-relaxed text-[color:var(--text-soft)]">{district.summary}</p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          <SearchSelect
            label="Sub-district"
            icon={Layers}
            value={selectedUpazila}
            onChange={(v) => setSelectedUpazila(v || 'all')}
            options={upazilaOptions}
            placeholder="All sub-districts"
            emptyText="No sub-district found"
          />
          <SearchSelect
            label="Category"
            icon={Grid2x2}
            value={category === 'all' ? null : category}
            onChange={(v) => setCategory(v || 'all')}
            options={categoryOptions}
            placeholder="All categories"
            emptyText="No category found"
          />
          <PlaceSearchBox
            places={places}
            onSelect={(place) => navigate(`/explore/place/${encodeURIComponent(place.slug)}`)}
          />
        </div>

        <div className="mt-5">
          <div className="mb-2 flex flex-wrap items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
            <Compass size={14} /> Tourist spots ({shownPlaces.length})
            {filterLabel ? <span className="normal-case text-emerald-300">· {filterLabel}</span> : null}
          </div>
          {shownPlaces.length ? (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {shownPlaces.map((place) => (
                <button
                  key={place.name}
                  type="button"
                  onClick={() => navigate(`/explore/place/${encodeURIComponent(place.slug)}`)}
                  className="group overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] text-left transition hover:-translate-y-0.5 hover:border-emerald-300/60 hover:bg-[color:var(--glass-hover)]"
                >
                  <Photo src={place.image} alt={place.name} className="h-32 w-full transition group-hover:brightness-110" />
                  <div className="p-3">
                    <div className="text-sm font-bold">{place.name}</div>
                    {place.upazila ? (
                      <div className="mt-0.5 inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-300">
                        <MapPin size={11} /> {place.upazila}
                      </div>
                    ) : null}
                    <div className="mt-1 line-clamp-2 text-[11px] leading-snug text-[color:var(--text-muted)]">
                      {place.summary}
                    </div>
                    <div className="mt-2 inline-flex items-center gap-1 text-[11px] font-semibold text-emerald-300">
                      View details <ArrowRight size={12} />
                    </div>
                  </div>
                </button>
              ))}
            </div>
          ) : (
            <div className="rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-4 text-xs text-[color:var(--text-muted)]">
              No tourist spots match these filters.
            </div>
          )}
        </div>

        <div className="mt-5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
            <TrainFront size={14} /> Railway stations ({rail.length})
          </div>
          {rail.length ? (
            <>
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {railVisible.map((station) => (
                  <StationCard key={station.slug} station={station} onOpen={() => openStation(station)} />
                ))}
              </div>
              {rail.length > 6 ? (
                <button
                  type="button"
                  onClick={() => setShowAllRail((v) => !v)}
                  className="mt-2 rounded-full bg-[color:var(--glass)] px-3 py-1.5 text-[11px] font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
                >
                  {showAllRail ? 'Show fewer stations' : `Show all ${rail.length} stations`}
                </button>
              ) : null}
            </>
          ) : (
            <div className="text-xs text-[color:var(--text-muted)]">No railway station in this district.</div>
          )}
        </div>

        {airports.length ? (
          <div className="mt-5">
            <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
              <Plane size={14} /> Airports ({airports.length})
            </div>
            <div className="grid gap-2 sm:grid-cols-2">
              {airports.map((airport) => (
                <StationCard key={airport.slug} station={airport} onOpen={() => openStation(airport)} />
              ))}
            </div>
          </div>
        ) : null}

        <div className="mt-5">
          <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
            <Bus size={14} /> Bus terminals ({buses.length})
          </div>
          {buses.length ? (
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {buses.map((terminal) => (
                <StationCard key={terminal.slug} station={terminal} onOpen={() => openStation(terminal)} />
              ))}
            </div>
          ) : (
            <div className="text-xs text-[color:var(--text-muted)]">No bus terminal in this district.</div>
          )}
        </div>
      </div>
    </main>
  )
}

function StationCard({ station, onOpen }) {
  const Icon = station.type === 'airport' ? Plane : station.type === 'bus_terminal' ? Bus : TrainFront
  return (
    <button
      type="button"
      onClick={onOpen}
      className="flex items-start gap-3 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-2.5 text-left transition hover:border-emerald-300/50 hover:bg-[color:var(--glass-hover)]"
    >
      {station.image ? (
        <Photo src={station.image} alt={station.name} className="h-16 w-16 shrink-0 rounded-xl" />
      ) : (
        <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-300">
          <Icon size={22} />
        </div>
      )}
      <div className="min-w-0">
        <div className="truncate text-xs font-bold sm:whitespace-normal">{station.name}</div>
        <div className="mt-0.5 line-clamp-2 text-[11px] leading-snug text-[color:var(--text-muted)]">{station.summary}</div>
      </div>
    </button>
  )
}
