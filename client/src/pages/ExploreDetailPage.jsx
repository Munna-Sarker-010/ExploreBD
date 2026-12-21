import { useMemo } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  MapPin,
  Clock,
  Navigation,
  ExternalLink,
  BookOpen,
  Compass,
  TrainFront,
  Bus,
  Plane,
} from 'lucide-react'
import bdData from '../data/bangladesh.json'
import { Photo, Credit, BackButton } from '../components/ExploreShared.jsx'

export default function ExploreDetailPage({ kind = 'place' }) {
  const { slug } = useParams()
  const navigate = useNavigate()
  const { places, stations, districts } = bdData

  const item = useMemo(() => {
    if (kind === 'place') return places.find((p) => p.slug === slug) || null
    return stations.find((s) => s.slug === slug) || null
  }, [kind, slug, places, stations])

  if (!item) {
    return (
      <main className="mx-auto max-w-3xl px-4 py-16">
        <BackButton />
        <div className="mt-6 rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--glass-strong)] p-6 text-center text-sm text-[color:var(--text-muted)]">
          We could not find this {kind === 'place' ? 'tourist spot' : 'station'}.
        </div>
      </main>
    )
  }

  const isPlace = kind === 'place'
  const districtObj = districts.find((d) => d.name === item.district) || null
  const typeLabel =
    item.type === 'airport'
      ? 'Airport'
      : item.type === 'railway_station'
      ? 'Railway station'
      : item.type === 'bus_terminal'
      ? 'Bus terminal'
      : 'Tourist spot'
  const Icon = item.type === 'airport' ? Plane : item.type === 'bus_terminal' ? Bus : TrainFront

  return (
    <main className="mx-auto max-w-3xl px-4 py-10 sm:py-14">
      <div className="mb-4">
        <BackButton />
      </div>

      <article className="overflow-hidden rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] shadow-2xl">
        <div className="relative">
          <Photo src={item.image} alt={item.name} className="h-56 w-full sm:h-72" />
          <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/20 to-transparent" />
          <div className="absolute bottom-3 left-4 right-4">
            <div className="mb-1 flex flex-wrap items-center gap-1.5 text-[11px] font-semibold text-emerald-200">
              <button
                type="button"
                onClick={() => navigate(`/explore/district/${encodeURIComponent(districtObj?.slug || '')}`)}
                className="inline-flex items-center gap-1 underline decoration-dotted underline-offset-2 hover:text-white"
              >
                <MapPin size={12} /> {item.district} District • {item.division} Division
              </button>
            </div>
            <h1 className="text-xl font-extrabold text-white sm:text-3xl">{item.name}</h1>
            <div className="mt-1 flex flex-wrap items-center gap-2 text-[11px] text-white/75">
              <span className="inline-flex items-center gap-1 rounded-full bg-white/10 px-2 py-0.5 font-semibold ring-1 ring-white/20">
                {isPlace ? <Compass size={12} /> : <Icon size={12} />} {typeLabel}
              </span>
              {item.category ? <span className="rounded-full bg-white/10 px-2 py-0.5">{item.category}</span> : null}
              {item.upazila ? <span className="rounded-full bg-white/10 px-2 py-0.5">{item.upazila} Upazila</span> : null}
              {item.status ? <span className="rounded-full bg-white/10 px-2 py-0.5">{item.status}</span> : null}
              {item.iata ? <span className="rounded-full bg-white/10 px-2 py-0.5">IATA: {item.iata}</span> : null}
              {item.icao ? <span className="rounded-full bg-white/10 px-2 py-0.5">ICAO: {item.icao}</span> : null}
            </div>
          </div>
        </div>

        <div className="space-y-4 p-5 sm:p-6">
          {item.image ? (
            <div className="-mt-1 text-right">
              <Credit item={item} />
            </div>
          ) : null}

          <div>
            <div className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-[color:var(--text-muted)]">
              <BookOpen size={13} /> {isPlace ? 'History and details' : 'About'}
            </div>
            <p className="whitespace-pre-line text-sm leading-relaxed text-[color:var(--text-soft)]">
              {isPlace ? item.history || item.summary : item.summary}
            </p>
          </div>

          {isPlace ? (
            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl bg-[color:var(--glass)] p-3 ring-1 ring-[color:var(--glass-border)]">
                <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-emerald-300">
                  <Clock size={13} /> Best time to visit
                </div>
                <div className="text-xs leading-relaxed text-[color:var(--text-soft)]">{item.bestTime}</div>
              </div>
              <div className="rounded-2xl bg-[color:var(--glass)] p-3 ring-1 ring-[color:var(--glass-border)]">
                <div className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-emerald-300">
                  <Navigation size={13} /> How to go
                </div>
                <div className="text-xs leading-relaxed text-[color:var(--text-soft)]">{item.howToGo}</div>
              </div>
            </div>
          ) : null}

          <div className="flex flex-wrap gap-2">
            {item.latitude && item.longitude ? (
              <a
                href={`https://www.google.com/maps?q=${item.latitude},${item.longitude}`}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full bg-[color:var(--glass)] px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
              >
                View on map <ExternalLink size={12} />
              </a>
            ) : null}

            {item.sourceUrl ? (
              <a
                href={item.sourceUrl}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full bg-[color:var(--glass)] px-3 py-1.5 text-xs font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
              >
                Read on Wikipedia <ExternalLink size={12} />
              </a>
            ) : null}
          </div>

          {isPlace ? (
            <div className="pt-2">
              <button
                type="button"
                onClick={() => navigate('/plan', { state: { destination: `${item.district}, Bangladesh` } })}
                className="inline-flex items-center gap-1.5 rounded-full bg-gradient-to-r from-emerald-500 to-green-600 px-4 py-2 text-xs font-semibold text-white shadow-md transition hover:brightness-110"
              >
                Plan a trip to {item.district} <ExternalLink size={12} />
              </button>
            </div>
          ) : null}
        </div>
      </article>
    </main>
  )
}
