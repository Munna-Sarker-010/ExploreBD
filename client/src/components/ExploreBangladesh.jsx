import { useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'
import {
  MapPin,
  TrainFront,
  Bus,
  ArrowRight,
  Compass,
  Plane,
  Info,
  Layers,
  Grid2x2,
  Building2,
} from 'lucide-react'
import bdData from '../data/bangladesh.json'
import { Photo } from './ExploreShared.jsx'
import { SearchSelect, PlaceSearchBox } from './SearchSelect.jsx'
import { PREFERENCE_CATEGORIES, placeMatchesCategory, categoryLabel } from '../utils/bdCategories.js'
import { topIndex } from '../utils/bdPopularity.js'

const CHIP =
  'rounded-full bg-[color:var(--glass)] px-2.5 py-1 text-[11px] font-medium text-[color:var(--text-soft)] ring-1 ring-[color:var(--glass-border)]'

const OTHER_UPAZILA = '__other__'

const cap = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : s)

export default function ExploreBangladesh() {
  const navigate = useNavigate()
  const { divisions, districts, places, stations } = bdData
  const [division, setDivision] = useState(null)
  const [district, setDistrict] = useState(null)
  const [upazila, setUpazila] = useState(null)
  const [category, setCategory] = useState('all')

  const POPULAR_DISTRICTS = [
    "Cox's Bazar", 'Bandarban', 'Rangamati', 'Khagrachhari', 'Sylhet',
    'Moulvibazar', 'Sunamganj', 'Habiganj', 'Chattogram', 'Dhaka',
    'Narayanganj', 'Gazipur', 'Khulna', 'Bagerhat', 'Satkhira',
    'Barishal', 'Patuakhali', 'Barguna', 'Bhola', 'Pirojpur',
    'Jhalokati', 'Rajshahi', 'Bogura', 'Naogaon', 'Natore', 'Pabna',
    'Sirajganj', 'Chapainawabganj', 'Joypurhat', 'Rangpur', 'Dinajpur',
    'Thakurgaon', 'Panchagarh', 'Nilphamari', 'Lalmonirhat', 'Kurigram',
    'Gaibandha', 'Mymensingh', 'Jamalpur', 'Netrokona', 'Sherpur',
    'Kishoreganj', 'Tangail', 'Manikganj', 'Munshiganj', 'Faridpur',
    'Madaripur', 'Gopalganj', 'Shariatpur', 'Rajbari', 'Magura',
    'Jhenaidah', 'Kushtia', 'Chuadanga', 'Meherpur', 'Jashore',
    'Cumilla', 'Feni', 'Noakhali', 'Lakshmipur', 'Chandpur',
    'Brahmanbaria', 'Habiganj'
  ]
  const districtRank = useMemo(() => {
    const m = new Map()
    POPULAR_DISTRICTS.forEach((name, i) => m.set(name, i))
    return m
  }, [])

  const divisionDistricts = useMemo(
    () => (division ? districts.filter((d) => d.division === division) : districts),
    [districts, division]
  )

  const sortedDistricts = useMemo(
    () => [...divisionDistricts].sort((a, b) => {
      const ra = districtRank.has(a.name) ? districtRank.get(a.name) : 999
      const rb = districtRank.has(b.name) ? districtRank.get(b.name) : 999
      if (ra !== rb) return ra - rb
      return a.name.localeCompare(b.name)
    }),
    [divisionDistricts, districtRank]
  )

  const districtObj = useMemo(() => districts.find((d) => d.name === district) || null, [districts, district])

  const divisionPlaces = useMemo(
    () => (division ? places.filter((p) => p.division === division) : places),
    [places, division]
  )

  const districtPlaces = useMemo(
    () => (district ? places.filter((p) => p.district === district) : []),
    [places, district]
  )

  const sortPlaces = (arr, cat = 'all') => {
    const prefs = cat && cat !== 'all' ? [cat] : []
    return [...arr].sort((a, b) => {
      if (prefs.length) {
        const ra = topIndex(a.name, prefs[0])
        const rb = topIndex(b.name, prefs[0])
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
  }

  const divisionOptions = useMemo(
    () => (divisions || []).map((d) => ({ value: d, label: d })),
    [divisions]
  )

  const districtOptions = useMemo(
    () => sortedDistricts.map((d) => ({ value: d.name, label: d.name })),
    [sortedDistricts]
  )

  const upazilaOptions = useMemo(() => {
    if (!districtObj) return []
    const inUpazila = (p, u) => (u === OTHER_UPAZILA ? !p.upazila : p.upazila === u)
    const opts = (districtObj.upazilas || []).map((u) => ({
      value: u,
      label: u,
      meta: `${districtPlaces.filter((p) => inUpazila(p, u) && placeMatchesCategory(p, category)).length} spots`,
    }))
    const otherCount = districtPlaces.filter(
      (p) => !p.upazila && placeMatchesCategory(p, category)
    ).length
    if (otherCount) {
      opts.push({ value: OTHER_UPAZILA, label: 'Other / not listed', meta: `${otherCount} spots` })
    }
    return opts
  }, [districtObj, districtPlaces, category])

  const categoryOptions = useMemo(
    () => PREFERENCE_CATEGORIES.map((c) => ({ value: c, label: categoryLabel(c) })),
    []
  )

  const isTouristPlace = (p) => {
    const name = (p?.name || '').toLowerCase()
    const junk = [' road', ' street', ' corner', ' intersection', ' crossing', ' junction', ' chowk', ' lane', ' avenue', ' highway', ' roundabout', ' more']
    return !junk.some((k) => name.includes(k.trim()))
  }
  const results = useMemo(() => {
    if (district) {
      if (!upazila) {
        if (category === 'all') return null
        return sortPlaces(districtPlaces.filter((p) => isTouristPlace(p) && placeMatchesCategory(p, category)), category)
      }
      return sortPlaces(districtPlaces.filter((p) => {
        const inUpazila = upazila === OTHER_UPAZILA ? !p.upazila : p.upazila === upazila
        return inUpazila && isTouristPlace(p) && placeMatchesCategory(p, category)
      }), category)
    }
    const base = division ? divisionPlaces : places
    if (category !== 'all') return sortPlaces(base.filter((p) => isTouristPlace(p) && placeMatchesCategory(p, category)), category)
    return null
  }, [district, upazila, category, districtPlaces, division, divisionPlaces, places])

  const stats = useMemo(
    () => ({
      districts: districts.length,
      places: places.length,
      rail: stations.filter((s) => s.type === 'railway_station').length,
      airports: stations.filter((s) => s.type === 'airport').length,
      buses: stations.filter((s) => s.type === 'bus_terminal').length,
    }),
    [districts, places, stations]
  )

  const showDistrictGrid = !district && category === 'all' && results === null
  const needsUpazila = Boolean(district && !upazila && category === 'all')

  const scopeParts = []
  if (division) scopeParts.push(division)
  if (district) scopeParts.push(district)
  if (upazila) scopeParts.push(upazila === OTHER_UPAZILA ? 'Other / not listed' : upazila)
  if (category !== 'all') scopeParts.push(categoryLabel(category))
  const scopeLabel = scopeParts.join(' › ')

  const pickDivision = (val) => {
    setDivision(val)
    setDistrict(null)
    setUpazila(null)
  }

  const pickDistrict = (val) => {
    setDistrict(val)
    setUpazila(null)
  }

  const pickUpazila = (val) => {
    setUpazila(val)
  }

  return (
    <section id="explore" className="mx-auto max-w-6xl px-4 py-16">
      <div className="mb-4">
        <button
          type="button"
          onClick={() => { if (window.history.length > 1) navigate(-1); else navigate('/') }}
          className="rounded-xl bg-[color:var(--glass)] px-4 py-2 text-sm ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
        >
          ← Back
        </button>
      </div>
      <div className="mb-6">
        <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-[color:var(--glass)] px-3 py-1 text-xs font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)]">
          <Compass size={14} /> 64 Districts • Real Places • Every Station
        </div>
        <h2 className="text-3xl font-bold">Explore Bangladesh</h2>
        <p className="mt-2 max-w-3xl text-sm text-[color:var(--text-muted)]">
          Pick a district, then a sub-district, then a category to find places. Or search a place name
          directly. Browse all 64 districts with photos, history and travel details for tourist spots,
          every railway station, all airports and district bus terminals.
        </p>
        <div className="mt-3 flex flex-wrap gap-2 text-[11px] text-[color:var(--text-muted)]">
          <span className={CHIP}>{stats.districts} districts</span>
          <span className={CHIP}>{stats.places} tourist spots</span>
          <span className={CHIP}>{stats.rail} railway stations</span>
          <span className={CHIP}>{stats.airports} airports</span>
          <span className={CHIP}>{stats.buses} bus terminals</span>
        </div>
      </div>

      <div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-5 backdrop-blur-xl">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
          <SearchSelect
            label="Division"
            icon={Building2}
            value={division}
            onChange={pickDivision}
            options={divisionOptions}
            clearable
            emptyText="No division found"
          />
          <SearchSelect
            label="District"
            icon={MapPin}
            value={district}
            onChange={pickDistrict}
            options={districtOptions}
            placeholder="Search district..."
            emptyText="No district found"
          />
          <SearchSelect
            label="Sub-district"
            icon={Layers}
            value={upazila}
            onChange={pickUpazila}
            options={upazilaOptions}
            disabled={!district}
            placeholder={district ? 'Search sub-district...' : 'Select district first'}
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

        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-[color:var(--text-muted)]">
          <div>
            {showDistrictGrid
              ? 'Showing all districts'
              : results !== null
              ? (
                <>
                  <span className="font-semibold text-[color:var(--text)]">{results.length}</span> place
                  {results.length === 1 ? '' : 's'}
                  {scopeLabel ? <> in <span className="font-semibold text-emerald-300">{scopeLabel}</span></> : null}
                </>
              )
              : null}
          </div>
          {division || district || category !== 'all' ? (
            <button
              type="button"
              onClick={() => {
                setDivision(null)
                setDistrict(null)
                setUpazila(null)
                setCategory('all')
              }}
              className="rounded-full bg-[color:var(--glass-strong)] px-3 py-1.5 text-[11px] font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
            >
              Clear filters
            </button>
          ) : null}
        </div>

        {showDistrictGrid ? (
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {sortedDistricts.map((d) => (
              <motion.button
                key={d.slug}
                type="button"
                whileHover={{ y: -3 }}
                onClick={() => navigate(`/explore/district/${encodeURIComponent(d.slug)}`)}
                className="overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] text-left transition hover:border-emerald-300/60 hover:bg-[color:var(--glass-hover)]"
              >
                <Photo src={d.image} alt={d.name} className="h-24 w-full" />
                <div className="p-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="text-sm font-bold">{d.name}</div>
                    <span className="rounded-full bg-emerald-500/10 px-2 py-0.5 text-[10px] font-semibold text-emerald-300">
                      {d.division}
                    </span>
                  </div>
                  <div className="mt-1.5 line-clamp-2 text-[11px] text-[color:var(--text-muted)]">
                    {d.places.slice(0, 3).join(' • ')}
                  </div>
                  <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-[color:var(--text-muted)]">
                    <span>{d.places.length} spots</span>
                    <span className="inline-flex items-center gap-1">
                      <TrainFront size={12} /> {d.railwayStations.length}
                    </span>
                    {d.airports?.length ? (
                      <span className="inline-flex items-center gap-1">
                        <Plane size={12} /> {d.airports.length}
                      </span>
                    ) : null}
                    <span className="inline-flex items-center gap-1">
                      <Bus size={12} /> {d.busTerminals.length}
                    </span>
                  </div>
                </div>
              </motion.button>
            ))}
          </div>
        ) : needsUpazila ? (
          <div className="mt-5 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] p-6 text-center">
            <div className="text-sm font-semibold text-[color:var(--text)]">
              {district} selected. Now pick a sub-district.
            </div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">
              Choose a sub-district from the box above to see its places. You can also add a category.
            </div>
            <button
              type="button"
              onClick={() => navigate(`/explore/district/${encodeURIComponent(districtObj?.slug || '')}`)}
              className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2 text-xs font-semibold text-white shadow-md transition hover:brightness-110"
            >
              Open {district} page <ArrowRight size={13} />
            </button>
          </div>
        ) : results && results.length ? (
          <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {results.map((place) => (
              <button
                key={place.slug}
                type="button"
                onClick={() => navigate(`/explore/place/${encodeURIComponent(place.slug)}`)}
                className="group overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] text-left transition hover:-translate-y-0.5 hover:border-emerald-300/60 hover:bg-[color:var(--glass-hover)]"
              >
                <Photo src={place.image} alt={place.name} className="h-32 w-full transition group-hover:brightness-110" />
                <div className="p-3">
                  <div className="text-sm font-bold">{place.name}</div>
                  <div className="mt-0.5 inline-flex items-center gap-1 text-[10px] font-semibold text-emerald-300">
                    <MapPin size={11} /> {place.district}
                    {place.upazila ? ` · ${place.upazila}` : ''}
                  </div>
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
          <div className="mt-5 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] p-6 text-center text-sm text-[color:var(--text-muted)]">
            No places match these filters. Try another sub-district or category.
          </div>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-2 text-[11px] text-[color:var(--text-muted)]">
        <Info size={13} />
        <span>
          Text comes from Wikipedia (CC BY-SA) and Wikidata. Photos come from Wikimedia Commons; each photo shows its
          photographer and license. Best-time notes are a general seasonal guide.
        </span>
      </div>
    </section>
  )
}
