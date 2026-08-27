import React, { useEffect, useMemo, useRef, useState } from 'react'
import {
  RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer,
  LineChart, Line, XAxis, YAxis, Tooltip, ReferenceLine, CartesianGrid,
} from 'recharts'
import { api } from './api'
import { RatingReality, Select, Section } from './ui'

const LINE = '#E2E5E0', FAINT = '#626C66', ACCENT = '#0E5B4C', POS = '#2E7D5A', NEG = '#B04E38', INK = '#16211C'
const gapColor = (g) => (g > 0.06 ? 'var(--amber)' : g < -0.06 ? 'var(--pos)' : 'var(--muted)')
const dotColor = (g) => (g > 0.06 ? 'var(--amber)' : g < -0.06 ? 'var(--pos)' : 'var(--faint)')
const tip = { background: '#fff', border: '1px solid #E2E5E0', borderRadius: 10, fontFamily: 'Inter Variable, sans-serif', fontSize: 12, color: INK }

export default function Operator({ meta }) {
  const [cities, setCities] = useState([])
  const [city, setCity] = useState('')
  const [hotels, setHotels] = useState([])
  const [pinned, setPinned] = useState(null)
  const [hovered, setHovered] = useState(null)
  const [cache, setCache] = useState({})
  const [aspect, setAspect] = useState(null)
  const cacheRef = useRef({})
  const timer = useRef(null)
  const labels = meta?.aspects || {}

  useEffect(() => { api.cities().then((c) => { setCities(c); setCity(c[0]?.city) }) }, [])
  useEffect(() => { if (city) api.hotels(city).then((h) => { setHotels(h); setPinned(null); setHovered(null) }) }, [city])

  async function ensure(id) {
    if (cacheRef.current[id]) return
    const d = await api.hotel(id)
    cacheRef.current[id] = d
    setCache((c) => ({ ...c, [id]: d }))
  }
  function preview(id) {
    clearTimeout(timer.current)
    timer.current = setTimeout(() => { setHovered(id); ensure(id) }, 130)
  }
  function leaveList() { clearTimeout(timer.current); setHovered(null) }
  function pin(id) { clearTimeout(timer.current); setPinned(id); setHovered(null); ensure(id) }

  const shownId = hovered || pinned
  const detail = shownId ? cache[shownId] : null

  useEffect(() => {
    if (detail && (!aspect || !detail.scorecard[aspect]))
      setAspect(detail.trends?.[0]?.aspect || Object.entries(detail.scorecard).sort((a, b) => b[1].n - a[1].n)[0]?.[0])
  }, [detail]) // eslint-disable-line

  const radarData = useMemo(() => detail ? Object.entries(detail.scorecard)
    .map(([a, v]) => ({ aspect: labels[a] || a, score: Math.round(((v.score + 1) / 2) * 100) })) : [], [detail])
  const series = useMemo(() => detail && aspect ? (detail.timeseries[aspect] || [])
    .map((p) => ({ q: p.month, sentiment: p.sentiment })) : [], [detail, aspect])
  const contradictions = useMemo(() => detail ? Object.entries(detail.scorecard)
    .map(([a, v]) => ({ a, ...v, pct: v.pos / (v.pos + v.neg || 1) }))
    .filter((x) => x.polarization >= 0.2 && (x.pos + x.neg) >= 20).sort((x, y) => y.polarization - x.polarization) : [], [detail])
  const trendColor = detail?.scorecard[aspect]?.trend_dir === 'declining' ? NEG
    : detail?.scorecard[aspect]?.trend_dir === 'improving' ? POS : ACCENT

  return (
    <div className="op">
      <div className="panel">
        <div className="panel-h">Portfolio</div>
        <span className="lbl">City</span>
        <Select value={city} onChange={setCity} searchable ariaLabel="City"
          options={cities.map((c) => ({ value: c.city, label: c.city, sublabel: `${c.n_hotels} hotels` }))} />
        <div className="hotel-list" onMouseLeave={leaveList}>
          {hotels.map((h) => {
            const on = pinned === h.hotel_id
            return (
              <button key={h.hotel_id} className={`hotel-item ${on ? 'pinned' : ''} ${hovered === h.hotel_id ? 'preview' : ''}`}
                onMouseEnter={() => preview(h.hotel_id)} onClick={() => pin(h.hotel_id)}>
                <span className="dot" style={{ background: dotColor(h.rating_reality_gap) }} />
                <span style={{ flex: 1, minWidth: 0 }}>
                  <span className="nm" style={{ display: 'block' }}>{h.hotel_name}</span>
                  <span className="sm">{h.category} · {h.n_reviews} reviews · {h.star_avg}★</span>
                </span>
                <span className="pin-hint">{on ? 'pinned' : 'hover'}</span>
              </button>
            )
          })}
        </div>
      </div>

      {!shownId ? (
        <div className="state"><div className="h">Hover a hotel</div>
          <div className="p">Move over any hotel to preview its intelligence; click to keep it open while you read.</div></div>
      ) : !detail ? (
        <div className="state"><div className="p">Reading the reviews…</div></div>
      ) : (
        <div className="op-detail">
          <div>
            <div className="od-head">
              <div>
                <div className="od-name">{detail.hotel_name}</div>
                <div className="od-meta">{detail.city} · {detail.category} · {detail.n_reviews} reviews{pinned === shownId ? '' : ' · preview'}</div>
              </div>
              <div className="od-badges">
                {detail.trends.slice(0, 3).map((t) => (
                  <span key={t.aspect} className={`badge ${t.dir === 'improving' ? 'up' : t.dir === 'declining' ? 'down' : ''}`}>
                    {t.dir === 'improving' ? '↗' : t.dir === 'declining' ? '↘' : '—'} {labels[t.aspect] || t.aspect} · {Math.round(t.conf * 100)}%
                  </span>
                ))}
              </div>
            </div>
            <div className="kpirow" style={{ marginTop: 18 }}>
              <div className="kpi"><div className="v">{detail.star_avg}</div><div className="l">avg stars</div></div>
              <div className="kpi"><div className="v" style={{ color: 'var(--accent)' }}>{detail.experience_score}</div><div className="l">measured exp.</div></div>
              <div className="kpi"><div className="v" style={{ color: gapColor(detail.rating_reality_gap) }}>{detail.rating_reality_gap > 0 ? '+' : ''}{detail.rating_reality_gap}</div><div className="l">rating gap</div></div>
              <div className="kpi"><div className="v">{Object.keys(detail.scorecard).length}</div><div className="l">aspects tracked</div></div>
            </div>
            <div style={{ marginTop: 20 }}><RatingReality star={detail.star_avg} experience={detail.experience_score} /></div>
          </div>

          <div className="op-charts">
            <div className="panel">
              <div className="panel-h">Aspect scorecard</div>
              <ResponsiveContainer width="100%" height={264}>
                <RadarChart data={radarData} outerRadius={80} margin={{ top: 6, right: 24, bottom: 6, left: 24 }}>
                  <PolarGrid stroke={LINE} />
                  <PolarAngleAxis dataKey="aspect" tick={{ fill: FAINT, fontSize: 10 }} />
                  <Radar dataKey="score" stroke={ACCENT} fill={ACCENT} fillOpacity={0.14} strokeWidth={2} />
                  <Tooltip contentStyle={tip} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
            <div className="panel">
              <div className="panel-h">How it's drifted</div>
              <Select value={aspect || ''} onChange={setAspect} ariaLabel="Aspect"
                options={Object.keys(detail.scorecard).map((a) => ({ value: a, label: labels[a] || a, sublabel: detail.scorecard[a].trend_dir !== 'stable' ? detail.scorecard[a].trend_dir : undefined }))} />
              <div style={{ height: 12 }} />
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={series} margin={{ top: 12, right: 10, bottom: 0, left: -18 }}>
                  <CartesianGrid stroke={LINE} vertical={false} />
                  <XAxis dataKey="q" tick={{ fill: FAINT, fontSize: 10.5 }} interval={0} />
                  <YAxis domain={[-1, 1]} tick={{ fill: FAINT, fontSize: 10.5 }} />
                  <ReferenceLine y={0} stroke={LINE} />
                  <Tooltip contentStyle={tip} />
                  <Line type="monotone" dataKey="sentiment" stroke={trendColor} strokeWidth={2.5} dot={{ r: 2.5, fill: trendColor }} />
                </LineChart>
              </ResponsiveContainer>
              <div className="drift-note">
                {detail.scorecard[aspect]?.trend_dir === 'stable' ? 'No statistically significant trend.'
                  : `${detail.scorecard[aspect]?.trend_dir} · ${Math.round((detail.scorecard[aspect]?.trend_conf || 0) * 100)}% confidence (Mann-Kendall, quarterly).`}
              </div>
            </div>
          </div>

          <div className="panel">
            {contradictions.length > 0 && (
              <Section title="Where reviewers disagree" defaultOpen={false}>
                <div className="contra">
                  {contradictions.map((c) => (
                    <div key={c.a} className="contra-row">
                      <span className="nm">{labels[c.a] || c.a}</span>
                      <div className="split">
                        <div style={{ width: `${c.pct * 100}%`, background: POS }} />
                        <div style={{ width: `${(1 - c.pct) * 100}%`, background: NEG }} />
                      </div>
                      <span className="num">{Math.round(c.pct * 100)} / {Math.round((1 - c.pct) * 100)}</span>
                    </div>
                  ))}
                </div>
              </Section>
            )}
            <Section title="In their words" defaultOpen={false}>
              {Object.keys(detail.evidence).map((a) => (
                <div key={a} className="ev-block">
                  <div className="h">{labels[a] || a}</div>
                  {(detail.evidence[a].pos || []).slice(0, 1).map((e, i) => (
                    <div className="aspect-q" key={'p' + i}>“{e.text}”<cite>{e.date} · {e.rating}★</cite></div>
                  ))}
                  {(detail.evidence[a].neg || []).slice(0, 1).map((e, i) => (
                    <div className="aspect-q" key={'n' + i} style={{ borderLeftColor: 'rgba(176,78,56,0.25)', marginTop: 8 }}>“{e.text}”<cite>{e.date} · {e.rating}★</cite></div>
                  ))}
                </div>
              ))}
            </Section>
          </div>
        </div>
      )}
    </div>
  )
}
