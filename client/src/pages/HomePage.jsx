import { useEffect, useMemo, useState } from 'react'
import { motion } from 'framer-motion'
import { useNavigate } from 'react-router-dom'

import heroImg from '../images/hero-bd.jpg'
import ExploreBangladesh from '../components/ExploreBangladesh.jsx'
import { createApiClient } from '../lib/apiClient.js'
import { useAuth } from '../state/auth/AuthProvider.jsx'
import { Send, Compass, Map } from 'lucide-react'

const travelerQuotes = [
  'Beautiful Bangladesh — rivers, hills, beaches and smiles.',
  'From the Sundarbans to Sajek Valley, every corner has a story.',
  'Take only memories, leave only footprints.',
  'Stop worrying about the potholes in the road and celebrate the journey.',
  'The journey is the reward — explore all 64 districts.',
  'A good traveller has no fixed plans, and is not intent on arriving.'
]

function SectionShell({ id, title, children }) {
  return (
    <section id={id} className="mx-auto max-w-6xl px-4 py-16">
      <div className="mb-6">
        <h2 className="text-3xl font-bold">{title}</h2>
        <div className="mt-2 text-sm text-[color:var(--text-muted)]"> </div>
      </div>
      {children}
    </section>
  )
}

function GlassCard({ icon, title, body }) {
  return (
    <motion.div
      className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 shadow-[var(--shadow-soft)] backdrop-blur-xl transition hover:bg-[color:var(--glass-hover)]"
      whileHover={{ y: -4 }}
      transition={{ duration: 0.2 }}
    >
      <div className="mb-3 flex items-center gap-3">
        <div className="grid h-10 w-10 place-items-center rounded-2xl bg-[color:var(--glass)] ring-1 ring-[color:var(--glass-border)]">
          {icon}
        </div>
        <div className="text-lg font-semibold">{title}</div>
      </div>
      <div className="text-sm text-[color:var(--text-muted)]">{body}</div>
    </motion.div>
  )
}

export default function HomePage() {
  const navigate = useNavigate()
  const api = useMemo(() => createApiClient(), [])
  const [quoteIdx, setQuoteIdx] = useState(0)
  const [videoUrl, setVideoUrl] = useState('')
  const [shareSuccess, setShareSuccess] = useState(null)
  const [sharing, setSharing] = useState(false)

  const socialVideoRegex = useMemo(() => {
    return new RegExp(
      String.raw`^(https?:\/\/)?([a-z0-9-]+\.)*` +
      String.raw`(facebook\.com|fb\.com|fb\.watch|instagram\.com|instagr\.am|x\.com|twitter\.com|tiktok\.com|snapchat\.com|linkedin\.com|youtube\.com|youtu\.be|pinterest\.com|pin\.it|reddit\.com|whatsapp\.com|wa\.me|telegram\.org|t\.me|telegram\.me|discord\.com|discord\.gg|discordapp\.com|vimeo\.com|threads\.net|medium\.com)` +
      String.raw`($|\/.*)`,
      'i'
    )
  }, [])

  const canShare = useMemo(() => socialVideoRegex.test(videoUrl.trim()), [socialVideoRegex, videoUrl])

  useEffect(() => {
    const t = setInterval(() => setQuoteIdx((i) => (i + 1) % travelerQuotes.length), 3500)
    return () => clearInterval(t)
  }, [])

  const { user, openAuthModal } = useAuth()

  const quote = useMemo(() => travelerQuotes[quoteIdx], [quoteIdx])

  const heroCards = user
    ? [
        { icon: <Send size={18} />, title: 'Start Planning Trip', body: 'Build a day-by-day plan', onClick: () => navigate('/plan') },
        { icon: <Compass size={18} />, title: 'Explore', body: '64 districts, real places', onClick: () => navigate('/explore') },
        { icon: <Map size={18} />, title: 'My Trips', body: 'Your saved plans', onClick: () => navigate('/trips') },
      ]
    : [
        { icon: <Send size={18} />, title: 'Start Planning Trip', body: 'Sign in to start your plan', onClick: () => openAuthModal('signin') },
        { icon: <Compass size={18} />, title: 'Explore', body: '64 districts, real places', onClick: () => navigate('/explore') },
      ]

  return (
    <main>
      <section
        id="home"
        className="relative min-h-[92vh] overflow-hidden"
        style={{
          backgroundImage: `url(${heroImg})`,
          backgroundSize: 'cover',
          backgroundPosition: 'center'
        }}
      >
        <div className="absolute inset-0 bg-gradient-to-r from-black/80 via-black/55 to-black/30" />
        <div className="absolute inset-0 bg-gradient-to-t from-[#04130d] via-transparent to-black/40" />

        <div className="relative mx-auto flex max-w-6xl flex-col items-start justify-center px-4 pb-16 pt-28 md:pt-24 text-white">
          <div className="mt-6 inline-flex items-center gap-2 rounded-full bg-white/10 px-4 py-1.5 text-xs font-semibold text-emerald-200 ring-1 ring-white/15 backdrop-blur-md">
            🇧🇩 Made for travellers in Bangladesh
          </div>

          <h1 className="mt-5 max-w-3xl text-5xl font-extrabold leading-[1.05] text-white drop-shadow-[0_20px_40px_rgba(0,0,0,0.45)] md:text-6xl">
            <span className="text-emerald-300">Explore Bangladesh</span>{' '}
            <span className="text-white-forced">with</span>{' '}
            <span className="text-red-300">ExploreBD</span>
          </h1>

          <p className="mt-4 max-w-2xl text-sm text-slate-200/90 md:text-base">
            AI trip plans for all 64 districts — real tourist places, real train stations and bus terminals.
          </p>

          <p className="mt-3 max-w-xl text-sm text-slate-300/80">“{quote}”</p>

          <div className={`mt-8 grid w-full gap-3 sm:grid-cols-2 ${user ? 'md:max-w-3xl md:grid-cols-3' : 'md:max-w-2xl'}`}>
            {heroCards.map((card) => (
              <motion.button
                key={card.title}
                type="button"
                onClick={card.onClick}
                whileHover={{ y: -3, scale: 1.01 }}
                whileTap={{ scale: 0.98 }}
                className="flex items-center gap-3 rounded-2xl border border-white/15 bg-white/10 p-4 text-left shadow-[var(--shadow-soft)] backdrop-blur-xl transition hover:border-emerald-300/60 hover:bg-white/20"
              >
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-white/10 text-emerald-200 ring-1 ring-white/15">
                  {card.icon}
                </span>
                <span className="min-w-0">
                  <span className="block text-sm font-semibold text-white-forced sm:text-base">{card.title}</span>
                  <span className="block text-xs text-slate-200/85">{card.body}</span>
                </span>
              </motion.button>
            ))}
          </div>


        </div>
      </section>

      <SectionShell id="about" title="About ExploreBD">
        <p className="mb-8 max-w-2xl text-sm text-[color:var(--text-muted)]">
          ExploreBD is your smart AI travel companion for Bangladesh. It creates personalised itineraries
          using weather, transport, and local insights. From the beaches of Cox's Bazar to the hills of
          Bandarban and the tea gardens of Sylhet, it helps you travel every corner of Bangladesh with ease.
        </p>

        <div className="grid gap-4 md:grid-cols-3">
          <GlassCard icon="🧠" title="AI-powered planning" body="Smart AI creates reliable, day-wise Bangladesh travel plans in seconds." />
          <GlassCard icon="🚉" title="Real stations & terminals" body="Train and bus plans use real railway stations and bus terminals of Bangladesh." />
          <GlassCard icon="🧭" title="All 64 districts" body="Discover real tourist places from every district of Bangladesh." />
          <GlassCard icon="❤️" title="Personalized" body="Made for solo travellers, with a clear day-by-day plan and a simple budget for one person." />
          <GlassCard icon="💬" title="ExploreBD Assistant" body="Chat with an AI assistant that knows your itinerary and suggests places across Bangladesh." />
        </div>
      </SectionShell>

      <SectionShell id="how-it-works" title="How It Works">
        <p className="mb-8 max-w-2xl text-sm text-[color:var(--text-muted)]">
          A smooth four-step journey from your travel idea to a complete Bangladesh itinerary:
        </p>

        <div className="grid gap-4 md:grid-cols-4">
          <motion.div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 backdrop-blur-xl" whileHover={{ y: -4 }}>
            <div className="text-3xl font-extrabold text-emerald-400">01</div>
            <div className="mt-2 text-sm font-semibold">Enter trip details</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Pick your origin and destination inside Bangladesh, dates, and preferences.</div>
          </motion.div>
          <motion.div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 backdrop-blur-xl" whileHover={{ y: -4 }}>
            <div className="text-3xl font-extrabold text-emerald-400">02</div>
            <div className="mt-2 text-sm font-semibold">AI processes data</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Our AI checks weather, real transport options, and local places.</div>
          </motion.div>
          <motion.div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 backdrop-blur-xl" whileHover={{ y: -4 }}>
            <div className="text-3xl font-extrabold text-emerald-400">03</div>
            <div className="mt-2 text-sm font-semibold">Get a smart itinerary</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Receive a day-wise plan with hotel suggestions and a clear budget breakdown.</div>
          </motion.div>
          <motion.div className="rounded-3xl border border-[color:var(--glass-border)] bg-[color:var(--glass)] p-6 backdrop-blur-xl" whileHover={{ y: -4 }}>
            <div className="text-3xl font-extrabold text-emerald-400">04</div>
            <div className="mt-2 text-sm font-semibold">Explore & customize</div>
            <div className="mt-1 text-xs text-[color:var(--text-muted)]">Ask the ExploreBD Assistant for place ideas, routes and tips for your trip.</div>
          </motion.div>
        </div>
      </SectionShell>

    </main>
  )
}
