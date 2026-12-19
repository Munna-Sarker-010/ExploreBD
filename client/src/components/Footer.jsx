import { motion } from 'framer-motion'
import { Link } from 'react-router-dom'

export default function Footer() {
  return (
    <footer className="mt-16 border-t border-[color:var(--glass-border)] bg-[color:var(--glass-strong)]">
      <div className="mx-auto max-w-6xl px-4 py-12">
        <div className="flex flex-col items-center gap-8">
          {/* Logo and Tagline */}
          <div className="flex flex-col items-center gap-4">
            <Link to="/#home" className="group inline-flex items-center gap-2">
              <motion.div
                className="h-10 w-10 overflow-hidden rounded-xl bg-white ring-1 ring-[color:var(--glass-border)]"
                whileHover={{ rotate: -5, scale: 1.05 }}
                transition={{ duration: 0.25 }}
              >
                <img src="/logo.png" alt="ExploreBD logo" className="h-full w-full object-cover" />
              </motion.div>
              <div className="flex items-baseline gap-0.5">
                <span className="text-lg font-extrabold text-[color:var(--text)]">Explore</span>
                <span className="text-lg font-extrabold text-orange-400">BD</span>
              </div>
            </Link>

            <p className="text-center text-sm text-[color:var(--text-muted)] max-w-md">
              AI-powered travel planning across Bangladesh — turning your ideas into smart, personalized itineraries.
            </p>
          </div>

          {/* Copyright */}
          <div className="text-center text-xs text-[color:var(--text-muted)] border-t border-[color:var(--glass-border)] pt-8 w-full">
            <div className="text-sm text-[color:var(--text-soft)] mb-1">© {new Date().getFullYear()} ExploreBD</div>
            <div>All Rights Reserved</div>
          </div>
        </div>
      </div>
    </footer>
  )
}
