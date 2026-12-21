import { useState } from 'react'
import { Camera, ArrowLeft } from 'lucide-react'

export function Photo({ src, alt, className = '' }) {
  const [failed, setFailed] = useState(false)
  if (!src || failed) {
    return (
      <div
        className={
          'flex items-center justify-center bg-gradient-to-br from-emerald-900/60 to-emerald-950/80 text-emerald-300/70 ' +
          className
        }
      >
        <Camera size={22} />
      </div>
    )
  }
  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      onError={() => setFailed(true)}
      className={'object-cover ' + className}
    />
  )
}

export function Credit({ item }) {
  if (!item?.imageCredit && !item?.imageLicense) return null
  const text = [item.imageCredit, item.imageLicense].filter(Boolean).join(' · ')
  return (
    <span className="text-[10px] text-[color:var(--text-muted)]">
      Photo:{' '}
      {item.imagePage ? (
        <a
          href={item.imagePage}
          target="_blank"
          rel="noreferrer"
          className="underline decoration-dotted underline-offset-2 hover:text-emerald-300"
        >
          {text}
        </a>
      ) : (
        text
      )}
    </span>
  )
}

export function BackButton() {
  return (
    <button
      type="button"
      onClick={() => window.history.back()}
      className="inline-flex items-center gap-1.5 rounded-full bg-[color:var(--glass)] px-4 py-2 text-xs font-semibold text-emerald-300 ring-1 ring-[color:var(--glass-border)] transition hover:bg-[color:var(--glass-hover)]"
    >
      <ArrowLeft size={14} /> Back
    </button>
  )
}
