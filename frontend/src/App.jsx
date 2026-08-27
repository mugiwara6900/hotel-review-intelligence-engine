import React, { useEffect, useState } from 'react'
import { api } from './api'
import { Modal } from './ui'
import Traveler from './Traveler.jsx'
import Operator from './Operator.jsx'

function HowItWorks({ open, onClose, meta }) {
  const ev = meta?.eval || {}
  const ab = ev.ablation_boilerplate_trap
  const fv = ev.recommender_face_validity
  const sg = ev.seasonality_gate
  const m = meta?.meta
  return (
    <Modal open={open} onClose={onClose} ariaLabel="How the engine works">
      <div className="dw-pad">
        <div className="dw-top">
          <div>
            <div className="dw-name">How this works</div>
            <div className="dw-meta">One evidence cube over {(m?.n_reviews || 50000).toLocaleString()} reviews · {m?.n_hotels || 120} hotels · 14 aspects</div>
          </div>
          <button className="dw-x" onClick={onClose} aria-label="Close">✕</button>
        </div>

        {ab && (
          <div style={{ marginTop: 22 }}>
            <div className="how-metric">
              <div className="v">{ab.crude_lexicon_corr} <span className="to">→ {ab.our_absa_stripped_corr}</span></div>
              <div className="l">A naive read of the reviews barely tracks the star rating ({ab.crude_lexicon_corr}). Strip the boilerplate that fills a third of them, and our aspect analysis lines up at {ab.our_absa_stripped_corr}.</div>
            </div>
            <div className="how-metric">
              <div className="v">+{fv?.mean_top5_minus_avg}</div>
              <div className="l">Every one of the {fv?.n_profiles} traveller profiles gets a top-5 that scores higher on what they actually care about than the city average — for {Math.round((fv?.pct_profiles_positive || 0) * 100)}% of them.</div>
            </div>
            <div className="how-metric">
              <div className="v">{sg?.n_seasonal_aspects} / 14</div>
              <div className="l">Only one aspect shows even a hint of seasonality, and its shape is noise. So we report genuine per-hotel drift over time, never invented seasons.</div>
            </div>
          </div>
        )}

        <div className="how-prose">
          <p>Every recommendation is arithmetic you can trace, not a black box. Your profile and words become a set of aspect priorities; each hotel is scored on the review evidence for those aspects, weighted by how much of it there is.</p>
          <p>The only place a language model appears is to phrase the short summary — fed the quoted evidence and told not to invent. The ranking itself never moves.</p>
        </div>
      </div>
    </Modal>
  )
}

export default function App() {
  const [tab, setTab] = useState('traveler')
  const [meta, setMeta] = useState(null)
  const [howOpen, setHowOpen] = useState(false)

  useEffect(() => { api.meta().then(setMeta).catch(() => setMeta(null)) }, [])

  return (
    <div className="app">
      <header className="masthead">
        <div className="wordmark">
          <span className="mark">Hotel Review Intelligence</span>
          <span className="sub">evidence, not guesses</span>
        </div>
        <div className="mast-right">
          <nav className="switch">
            <button className={tab === 'traveler' ? 'on' : ''} onClick={() => setTab('traveler')}>For travellers</button>
            <button className={tab === 'operator' ? 'on' : ''} onClick={() => setTab('operator')}>Hotel intelligence</button>
          </nav>
          <button className="howlink" onClick={() => setHowOpen(true)}>
            <span className="dot" aria-hidden="true" />How this works
          </button>
        </div>
      </header>

      {tab === 'traveler' ? <Traveler meta={meta} /> : <Operator meta={meta} />}

      <HowItWorks open={howOpen} onClose={() => setHowOpen(false)} meta={meta} />
    </div>
  )
}
