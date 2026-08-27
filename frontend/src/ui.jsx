import React, { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

export const sentColor = (s) => (s > 0.15 ? 'var(--pos)' : s < -0.15 ? 'var(--neg)' : 'var(--amber)')
export const sentText = (s) => `${s >= 0 ? '+' : ''}${s.toFixed(2)}`

/* ---- custom editorial dropdown (portal, keyboard, optional filter) ---- */
export function Select({ value, onChange, options, placeholder = 'Select', ariaLabel, searchable = false, align = 'left' }) {
  const [open, setOpen] = useState(false)
  const [q, setQ] = useState('')
  const [active, setActive] = useState(0)
  const [pos, setPos] = useState(null)
  const btnRef = useRef(null)
  const panelRef = useRef(null)
  const current = options.find((o) => o.value === value)
  const filtered = searchable && q ? options.filter((o) => (o.label + (o.sublabel || '')).toLowerCase().includes(q.toLowerCase())) : options

  const place = () => {
    const r = btnRef.current?.getBoundingClientRect()
    if (!r) return
    const below = window.innerHeight - r.bottom
    const up = below < 280 && r.top > below
    setPos({ left: align === 'right' ? r.right - Math.max(r.width, 240) : r.left, width: Math.max(r.width, 240),
      top: up ? undefined : r.bottom + 6, bottom: up ? window.innerHeight - r.top + 6 : undefined })
  }
  useLayoutEffect(() => { if (open) place() }, [open])
  useEffect(() => {
    if (!open) return
    const onDoc = (e) => { if (!panelRef.current?.contains(e.target) && !btnRef.current?.contains(e.target)) setOpen(false) }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
      else if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(a + 1, filtered.length - 1)) }
      else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)) }
      else if (e.key === 'Enter') { const o = filtered[active]; if (o) { onChange(o.value); setOpen(false) } }
    }
    document.addEventListener('mousedown', onDoc)
    document.addEventListener('keydown', onKey)
    window.addEventListener('resize', place); window.addEventListener('scroll', place, true)
    return () => { document.removeEventListener('mousedown', onDoc); document.removeEventListener('keydown', onKey); window.removeEventListener('resize', place); window.removeEventListener('scroll', place, true) }
  }, [open, filtered, active])
  useEffect(() => { if (open) { setQ(''); setActive(Math.max(0, filtered.findIndex((o) => o.value === value))) } }, [open])

  return (
    <div className="sel">
      <button type="button" className={`sel-btn ${open ? 'open' : ''}`} ref={btnRef} aria-haspopup="listbox"
        aria-expanded={open} aria-label={ariaLabel} onClick={() => setOpen((o) => !o)}>
        <span className={current ? '' : 'ph'}>{current ? current.label : placeholder}</span>
        <span className="sel-caret" aria-hidden="true">⌄</span>
      </button>
      {open && pos && createPortal(
        <div className="sel-panel" ref={panelRef} role="listbox" aria-label={ariaLabel}
          style={{ left: pos.left, top: pos.top, bottom: pos.bottom, width: pos.width }}>
          {searchable && (
            <input className="sel-search" autoFocus placeholder="Type to filter…" value={q}
              onChange={(e) => { setQ(e.target.value); setActive(0) }} />
          )}
          <div className="sel-list">
            {filtered.map((o, i) => (
              <button type="button" key={o.value} role="option" aria-selected={o.value === value}
                className={`sel-opt ${o.value === value ? 'on' : ''} ${i === active ? 'active' : ''}`}
                onMouseEnter={() => setActive(i)} onClick={() => { onChange(o.value); setOpen(false) }}>
                <span className="sel-opt-l">{o.label}</span>
                {o.sublabel && <span className="sel-opt-s">{o.sublabel}</span>}
              </button>
            ))}
            {filtered.length === 0 && <div className="sel-empty">Nothing matches</div>}
          </div>
        </div>, document.body)}
    </div>
  )
}

/* ---- animated count-up ---- */
export function useCountUp(target, ms = 750) {
  const [v, setV] = useState(target)
  useEffect(() => {
    if (window.matchMedia?.('(prefers-reduced-motion: reduce)').matches || document.hidden) { setV(target); return }
    let raf, start, done = false
    setV(0)
    const tick = (t) => {
      if (!start) start = t
      const p = Math.min(1, (t - start) / ms)
      setV(Math.round(target * (1 - Math.pow(1 - p, 3))))
      if (p < 1) raf = requestAnimationFrame(tick)
      else done = true
    }
    raf = requestAnimationFrame(tick)
    const fb = setTimeout(() => { if (!done) setV(target) }, ms + 250) // guarantee final value if rAF stalls
    return () => { cancelAnimationFrame(raf); clearTimeout(fb) }
  }, [target, ms])
  return v
}
export function MatchPct({ value }) { return <>{useCountUp(value)}%</> }

/* ---- centered modal ---- */
export function Modal({ open, onClose, ariaLabel, children, wide }) {
  const panelRef = useRef(null)
  useEffect(() => {
    if (!open) return
    const lastFocused = document.activeElement
    const onKey = (e) => {
      if (e.key === 'Escape') { onClose(); return }
      if (e.key !== 'Tab') return
      const f = panelRef.current?.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')
      if (!f || !f.length) return
      const first = f[0], last = f[f.length - 1]
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus() }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus() }
    }
    document.addEventListener('keydown', onKey)
    const prev = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    panelRef.current?.focus()
    return () => { document.removeEventListener('keydown', onKey); document.body.style.overflow = prev; lastFocused?.focus?.() }
  }, [open, onClose])
  return createPortal(
    <div className={`modal-scrim ${open ? 'open' : ''}`} onClick={onClose}
      style={{ pointerEvents: open ? 'auto' : 'none' }} aria-hidden={!open}>
      <div className={`modal ${wide ? 'wide' : ''} ${open ? 'open' : ''}`} role="dialog" aria-modal="true" aria-label={ariaLabel}
        tabIndex={-1} ref={panelRef} onClick={(e) => e.stopPropagation()}
        style={{ visibility: open ? 'visible' : 'hidden' }}>
        {open && children}
      </div>
    </div>, document.body)
}

/* ---- collapsible section (animated) ---- */
export function Section({ title, defaultOpen = true, children }) {
  const [open, setOpen] = useState(defaultOpen)
  return (
    <div className={`sect ${open ? 'open' : ''}`}>
      <button type="button" className="sect-h" onClick={() => setOpen((o) => !o)} aria-expanded={open}>
        <span>{title}</span><span className="sect-caret" aria-hidden="true">⌄</span>
      </button>
      <div className="sect-body"><div className="sect-inner">{children}</div></div>
    </div>
  )
}

/* ---- rating-vs-reality gauge (full) ---- */
export function RatingReality({ star, experience }) {
  const toPct = (x) => Math.max(3, Math.min(97, ((x - 1) / 4) * 100))
  const gap = star - experience
  const over = gap > 0.06, under = gap < -0.06
  return (
    <div className="gauge">
      <div className="lab">
        {over && <><b className="over">Rated {gap.toFixed(2)}★ above the reviews.</b> The stars flatter it.</>}
        {under && <><b className="under">Rated {Math.abs(gap).toFixed(2)}★ below the reviews.</b> Quietly underrated.</>}
        {!over && !under && <>Stars and the measured experience agree.</>}
      </div>
      <div className="gtrack">
        <div className="gtick exp" style={{ left: `${toPct(experience)}%` }} />
        <div className="gtick star" style={{ left: `${toPct(star)}%` }} />
      </div>
      <div className="glegend">
        <span><i className="sw exp" /> reviews {experience.toFixed(2)}</span>
        <span><i className="sw star" /> stars {star.toFixed(2)}</span>
      </div>
    </div>
  )
}

/* ---- compact inline rating-vs-reality bar (list rows) ---- */
export function InlineRR({ star, experience }) {
  const toPct = (x) => Math.max(4, Math.min(96, ((x - 1) / 4) * 100))
  const gap = star - experience
  if (Math.abs(gap) <= 0.06) return null
  const over = gap > 0
  return (
    <span className={`irr ${over ? 'over' : 'under'}`} title={`stars ${star.toFixed(2)} vs reviews ${experience.toFixed(2)}`}>
      <span className="irr-track">
        <span className="irr-tick exp" style={{ left: `${toPct(experience)}%` }} />
        <span className="irr-tick star" style={{ left: `${toPct(star)}%` }} />
      </span>
      {over ? `rated ${gap.toFixed(2)}★ above its reviews` : `underrated by ${Math.abs(gap).toFixed(2)}★`}
    </span>
  )
}
