import { useEffect, useMemo, useRef, useState } from 'react'
import { ChevronDown, Search, X, MapPin } from 'lucide-react'

const BOX =
  'group relative flex h-14 w-full items-center rounded-2xl bg-[color:var(--glass-strong)] px-3 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)] focus:outline-none focus:ring-emerald-400/60'

/**
 * Dropdown box. The chosen value is shown on one line in the middle of the box.
 * The label floats on the top border edge (half outside, half inside) once a
 * value is selected. The list opens below the box and can be filtered by typing.
 * options: [{ value, label, meta? }]
 */
export function SearchSelect({
  label,
  icon: Icon,
  value,
  onChange,
  options,
  disabled = false,
  clearable = true,
  emptyText = 'No match found',
}) {
  const [open, setOpen] = useState(false)
  const [term, setTerm] = useState('')
  const rootRef = useRef(null)
  const inputRef = useRef(null)

  const selected = options.find((o) => o.value === value) || null

  useEffect(() => {
    if (disabled) setOpen(false)
  }, [disabled])

  useEffect(() => {
    if (!open) return undefined
    const onDown = (e) => {
      if (rootRef.current && !rootRef.current.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      window.removeEventListener('keydown', onKey)
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    setTerm('')
    const id = requestAnimationFrame(() => inputRef.current?.focus())
    return () => cancelAnimationFrame(id)
  }, [open])

  const filtered = useMemo(() => {
    const q = term.trim().toLowerCase()
    if (!q) return options
    return options.filter((o) => `${o.label} ${o.meta || ''}`.toLowerCase().includes(q))
  }, [options, term])

  const pick = (val) => {
    onChange(val)
    setOpen(false)
  }

  const showLabelTop = Boolean(selected)

  return (
    <div ref={rootRef} className="relative">
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled}
        onClick={() => !disabled && setOpen((v) => !v)}
        onKeyDown={(e) => {
          if (disabled) return
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            setOpen((v) => !v)
          }
          if (e.key === 'Escape') setOpen(false)
        }}
        className={
          BOX +
          (disabled ? ' cursor-not-allowed opacity-50' : ' cursor-pointer') +
          (open ? ' ring-emerald-400/60' : '')
        }
      >
        <span className="flex w-9 shrink-0 items-center justify-center">
          {Icon ? <Icon size={15} className="text-emerald-300" /> : null}
        </span>

        {showLabelTop ? (
          <span className="pointer-events-none absolute left-3 top-0 -translate-y-1/2 rounded-md bg-[color:var(--glass-strong)] px-1.5 text-[10px] font-semibold uppercase tracking-wide text-[color:var(--text-muted)] transition-colors group-hover:bg-[color:var(--glass-hover)]">
            {label}
          </span>
        ) : (
          <span className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm font-medium text-[color:var(--text)]">
            {label}
          </span>
        )}

        {showLabelTop ? (
          <span className="flex min-w-0 flex-1 items-center justify-center truncate text-center text-sm font-semibold text-[color:var(--text)]">
            {selected.label}
            {selected.meta ? (
              <span className="ml-1.5 text-xs font-normal text-[color:var(--text-soft)]">
                {selected.meta}
              </span>
            ) : null}
          </span>
        ) : null}

        <span className="ml-auto flex w-9 shrink-0 items-center justify-center gap-1">
          {selected && clearable && !disabled ? (
            <span
              role="button"
              aria-label={`Clear ${label}`}
              tabIndex={-1}
              onClick={(e) => {
                e.stopPropagation()
                onChange(null)
              }}
              className="rounded-full p-0.5 text-[color:var(--text-muted)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]"
            >
              <X size={13} />
            </span>
          ) : null}
          <ChevronDown
            size={15}
            className={
              'text-[color:var(--text-muted)] transition ' + (open ? 'rotate-180' : '')
            }
          />
        </span>
      </div>

      {open ? (
        <div className="absolute left-0 right-0 z-50 mt-2 overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] shadow-2xl">
          <div className="flex items-center gap-2 border-b border-[color:var(--glass-border)] px-3 py-2">
            <Search size={14} className="shrink-0 text-[color:var(--text-muted)]" />
            <input
              ref={inputRef}
              value={term}
              onChange={(e) => setTerm(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Escape') setOpen(false)
                if (e.key === 'Enter' && filtered.length) {
                  e.preventDefault()
                  pick(filtered[0].value)
                }
              }}
              placeholder=""
              className="w-full bg-transparent text-sm outline-none placeholder:text-[color:var(--text-muted)]"
            />
            {term ? (
              <button
                type="button"
                aria-label="Clear text"
                onClick={() => setTerm('')}
                className="rounded-full p-0.5 text-[color:var(--text-muted)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]"
              >
                <X size={12} />
              </button>
            ) : null}
          </div>
          <div className="max-h-64 overflow-y-auto p-1.5">
            {filtered.length ? (
              filtered.map((o) => {
                const active = o.value === value
                return (
                  <button
                    key={String(o.value)}
                    type="button"
                    onClick={() => pick(o.value)}
                    className={
                      'flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs transition ' +
                      (active
                        ? 'bg-gradient-to-r from-emerald-500 to-green-600 font-semibold text-white'
                        : 'text-[color:var(--text-soft)] hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]')
                    }
                  >
                    <span className="truncate">{o.label}</span>
                    {o.meta ? (
                      <span
                        className={
                          'shrink-0 text-[10px] ' +
                          (active ? 'text-white/80' : 'text-[color:var(--text-muted)]')
                        }
                      >
                        {o.meta}
                      </span>
                    ) : null}
                  </button>
                )
              })
            ) : (
              <div className="px-3 py-4 text-center text-xs text-[color:var(--text-muted)]">
                {emptyText}
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  )
}

/**
 * Type letters to search a place. Suggestions appear as you type.
 * Click a suggestion to open that place page.
 */
export function PlaceSearchBox({ places, onSelect, label = 'Specific place' }) {
  const [term, setTerm] = useState('')
  const [open, setOpen] = useState(false)
  const [focused, setFocused] = useState(false)
  const rootRef = useRef(null)

  useEffect(() => {
    const onDown = (e) => {
      if (rootRef.current && !rootRef.current.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  const results = useMemo(() => {
    const q = term.trim().toLowerCase()
    if (!q) return []
    const scored = []
    for (const p of places) {
      const name = (p.name || '').toLowerCase()
      let score = -1
      if (name.startsWith(q)) score = 0
      else if (name.split(/\s+/).some((w) => w.startsWith(q))) score = 1
      else if (name.includes(q)) score = 2
      else if (
        (p.district || '').toLowerCase().includes(q) ||
        (p.upazila || '').toLowerCase().includes(q)
      )
        score = 3
      if (score >= 0) scored.push([score, name.length, p])
    }
    scored.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2].name.localeCompare(b[2].name))
    return scored.slice(0, 12).map((x) => x[2])
  }, [places, term])

  const choose = (place) => {
    setOpen(false)
    setTerm('')
    onSelect(place)
  }

  const showLabelTop = focused || term.trim().length > 0

  return (
    <div ref={rootRef} className="relative">
      <div className={BOX + (open ? ' ring-emerald-400/60' : '')}>
        <span className="flex w-9 shrink-0 items-center justify-center">
          <MapPin size={15} className="text-emerald-300" />
        </span>

        {showLabelTop ? (
          <span className="pointer-events-none absolute left-3 top-0 -translate-y-1/2 rounded-md bg-[color:var(--glass-strong)] px-1.5 text-[10px] font-semibold uppercase tracking-wide text-[color:var(--text-muted)] transition-colors group-hover:bg-[color:var(--glass-hover)]">
            {label}
          </span>
        ) : (
          <span className="pointer-events-none absolute inset-0 flex items-center justify-center text-sm font-medium text-[color:var(--text)]">
            {label}
          </span>
        )}

        <input
          value={term}
          onChange={(e) => {
            setTerm(e.target.value)
            setOpen(true)
          }}
          onFocus={() => {
            setFocused(true)
            setOpen(true)
          }}
          onBlur={() => setFocused(term.trim().length > 0)}
          onKeyDown={(e) => {
            if (e.key === 'Escape') setOpen(false)
            if (e.key === 'Enter' && results.length) {
              e.preventDefault()
              choose(results[0])
            }
          }}
          placeholder=""
          className="min-w-0 flex-1 bg-transparent text-sm outline-none"
        />

        <span className="flex w-9 shrink-0 items-center justify-center">
          {term ? (
            <button
              type="button"
              aria-label="Clear place search"
            onClick={() => {
              setTerm('')
              setOpen(false)
              setFocused(false)
            }}
            className="rounded-full p-1 text-[color:var(--text-muted)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]"
          >
            <X size={13} />
          </button>
        ) : (
          <Search size={14} className="shrink-0 text-[color:var(--text-muted)]" />
        )}
        </span>
      </div>

      {open && term.trim() ? (
        <div className="absolute left-0 right-0 z-50 mt-2 overflow-hidden rounded-2xl border border-[color:var(--glass-border)] bg-[color:var(--bg-1)] shadow-2xl">
          <div className="max-h-64 overflow-y-auto p-1.5">
            {results.length ? (
              results.map((p) => (
                <button
                  key={p.slug}
                  type="button"
                  onClick={() => choose(p)}
                  className="flex w-full items-center justify-between gap-2 rounded-xl px-3 py-2 text-left text-xs text-[color:var(--text-soft)] transition hover:bg-[color:var(--glass-hover)] hover:text-[color:var(--text)]"
                >
                  <span className="truncate font-semibold">{p.name}</span>
                  <span className="shrink-0 text-[10px] text-[color:var(--text-muted)]">
                    {p.district}
                    {p.upazila ? ` · ${p.upazila}` : ''}
                  </span>
                </button>
              ))
            ) : (
              <div className="px-3 py-4 text-center text-xs text-[color:var(--text-muted)]">
                No place matches “{term.trim()}”.
              </div>
            )}
          </div>
        </div>
      ) : null}
    </div>
  )
}
