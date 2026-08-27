import React, { useEffect, useState } from 'react'
import { api } from './api'
import { Modal, Select, RatingReality, InlineRR, MatchPct, sentColor, sentText } from './ui'

const fit = (s, n) => ((s + 1) / 2) * (0.55 + 0.45 * (n / (n + 15)))

const ASPECT_PHRASE = {
  service: 'attentive service', location: 'a central location', wifi: 'reliable wifi and a workspace',
  quiet: 'quiet, restful rooms', value: 'genuine value', cleanliness: 'spotless rooms', food: 'excellent dining',
  wellness: 'a fine spa', family: 'family facilities', accessibility: 'step-free access',
  safety: 'a real sense of safety', beach: 'beach access', nightlife: 'lively nightlife', culture: 'local character',
}
function composeReason(why) {
  if (!why?.length) return 'A balanced, all-round fit.'
  const ph = why.slice(0, 3).map((w) => ASPECT_PHRASE[w.aspect] || w.aspect_label.toLowerCase())
  if (ph.length === 1) return `Chosen for ${ph[0]}.`
  if (ph.length === 2) return `Chosen for ${ph[0]}, plus ${ph[1]}.`
  return `Chosen for ${ph[0]}, with ${ph[1]} and ${ph[2]} close behind.`
}

const EXAMPLES = [
  'a quiet room with great wifi in Tokyo',
  'somewhere central and walkable in Lisbon',
  'a family hotel with a pool in Barcelona',
  'step-free and close to everything in London',
]

function DetailModal({ open, onClose, rec, priority, profileDesc }) {
  const [summary, setSummary] = useState(null)
  const [busy, setBusy] = useState(false)
  useEffect(() => { setSummary(null) }, [rec?.hotel_id])
  if (!rec) return <Modal open={open} onClose={onClose} ariaLabel="Hotel detail" />
  async function explain() {
    setBusy(true)
    try { setSummary(await api.summarize(rec, profileDesc)) }
    catch { setSummary({ summary: 'Summary unavailable right now.', source: 'error' }) }
    finally { setBusy(false) }
  }
  const t = rec.trust
  return (
    <Modal open={open} onClose={onClose} ariaLabel={`Why ${rec.hotel_name} fits`}>
      <div className="dw-pad">
        <div className="dw-top">
          <div>
            <div className="dw-name">{rec.hotel_name}</div>
            <div className="dw-meta">{rec.city} · {rec.category} · rank {rec.rank} of your shortlist</div>
          </div>
          <button className="dw-x" onClick={onClose} aria-label="Close">✕</button>
        </div>

        <div className="dw-match">
          <span className="p"><MatchPct value={Math.round(rec.match_score * 100)} /></span>
          <span className="l">match to what you asked for</span>
        </div>

        <RatingReality star={t.star_rating} experience={t.trust_weighted_rating} />

        <div className="dw-sec">Why it fits you</div>
        {rec.why.map((w) => (
          <div className="aspect" key={w.aspect}>
            <div className="aspect-top">
              <span className="aspect-nm">{w.aspect_label}<span className="n">{w.reviews_considered} reviews</span></span>
              <span className="aspect-v" style={{ color: sentColor(w.hotel_sentiment) }}>{sentText(w.hotel_sentiment)}</span>
            </div>
            <div className="aspect-bar"><i style={{ width: `${Math.round(((w.hotel_sentiment + 1) / 2) * 100)}%`, background: sentColor(w.hotel_sentiment) }} /></div>
            {w.evidence.slice(0, 1).map((e, i) => (
              <div className="aspect-q" key={i}>“{e.snippet}”<cite>{e.date} · rated {e.rating}★</cite></div>
            ))}
          </div>
        ))}

        <div className="dw-sec">The math</div>
        <div className="math">
          <div className="h">your priorities × this hotel's evidence</div>
          <table><tbody>
            {rec.why.map((w) => {
              const p = priority?.[w.aspect] ?? 0
              const f = fit(w.hotel_sentiment, w.reviews_considered)
              return (<tr key={w.aspect}><td className="a">{w.aspect}</td><td>{p.toFixed(2)} × {f.toFixed(2)}</td><td className="r">{(p * f).toFixed(2)}</td></tr>)
            })}
            <tr className="tot"><td className="a">match</td><td>weighted + budget fit</td><td className="r">{Math.round(rec.match_score * 100)}%</td></tr>
          </tbody></table>
        </div>

        {rec.trend?.filter((tr) => tr.direction !== 'stable').map((tr) => (
          <div className="trend-line" key={tr.aspect}>
            <span className={tr.direction === 'improving' ? 'up' : 'down'}>{tr.direction === 'improving' ? '↗' : '↘'} {tr.aspect_label} is {tr.direction}</span> — {Math.round(tr.confidence * 100)}% confidence over the last two years.
          </div>
        ))}
        {rec.caveats?.map((c, i) => (<div className="caveat" key={i}><span className="m">—</span><span>{c}</span></div>))}

        <div className="explain-row">
          <button className="btn-quiet" onClick={explain} disabled={busy}>{busy ? 'Writing…' : 'Explain this in words'}</button>
          {summary && (<div className="summary">{summary.summary}<span className="src">phrased from the evidence · {summary.source}</span></div>)}
        </div>
      </div>
    </Modal>
  )
}

function CompareModal({ open, onClose, recs, data, priority, labels }) {
  const N = recs.length
  const aspList = Object.entries(priority || {}).sort((a, b) => b[1] - a[1]).map(([a]) => a).slice(0, 8)
  const cols = `168px repeat(${N}, minmax(0, 1fr))`
  return (
    <Modal open={open} onClose={onClose} wide ariaLabel="Compare hotels">
      <div className="dw-pad">
        <div className="dw-top">
          <div><div className="dw-name">Side by side</div><div className="dw-meta">{N} hotels, on the aspects you care about most</div></div>
          <button className="dw-x" onClick={onClose} aria-label="Close">✕</button>
        </div>
        <div className="cmp-grid" style={{ gridTemplateColumns: cols }}>
          <div className="cmp-corner" />
          {recs.map((h) => {
            const gap = h.trust.rating_reality_gap
            return (
              <div className="cmp-h" key={h.hotel_id}>
                <div className="nm">{h.hotel_name}</div>
                <div className="sub">{h.city} · {h.category}</div>
                <div className="mt">{Math.round(h.match_score * 100)}%</div>
                {Math.abs(gap) > 0.06 && <div className={`gap ${gap > 0 ? 'over' : 'under'}`}>{gap > 0 ? `rated +${gap.toFixed(2)}★` : `underrated ${Math.abs(gap).toFixed(2)}★`}</div>}
              </div>
            )
          })}
          {aspList.map((a) => {
            const scores = recs.map((h) => data[h.hotel_id]?.scorecard?.[a]?.score)
            const valid = scores.filter((s) => s != null)
            const best = valid.length ? Math.max(...valid) : null
            return (
              <React.Fragment key={a}>
                <div className="cmp-asp">{labels[a] || a}</div>
                {recs.map((h, i) => {
                  const s = scores[i]
                  if (s == null) return <div className="cmp-cell" key={h.hotel_id}><span className="cmp-dash">no evidence</span></div>
                  return (
                    <div className={`cmp-cell ${s === best && s > 0.1 ? 'best' : ''}`} key={h.hotel_id}>
                      <span className="v" style={{ color: sentColor(s) }}>{sentText(s)}</span>
                      <span className="bar"><i style={{ width: `${Math.round(((s + 1) / 2) * 100)}%`, background: sentColor(s) }} /></span>
                    </div>
                  )
                })}
              </React.Fragment>
            )
          })}
        </div>
      </div>
    </Modal>
  )
}

export default function Traveler({ meta }) {
  const [tree, setTree] = useState([])
  const [cities, setCities] = useState([])
  const [archetype, setArchetype] = useState('')
  const [profileId, setProfileId] = useState('')
  const [query, setQuery] = useState('')
  const [city, setCity] = useState('')
  const [res, setRes] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(false)
  const [selected, setSelected] = useState(null)
  const [runId, setRunId] = useState(0)
  const [pins, setPins] = useState([])
  const [cmpData, setCmpData] = useState({})
  const [cmpOpen, setCmpOpen] = useState(false)

  useEffect(() => {
    api.personas().then(setTree).catch(() => {})
    api.cities().then(setCities).catch(() => {})
  }, [])

  const group = tree.find((g) => g.archetype === archetype)
  const variants = group?.variants || []
  const profileDesc = variants.find((v) => v.profile_id === profileId)?.description
  const labels = meta?.aspects || {}

  function pickArchetype(name) {
    setArchetype(name)
    const g = tree.find((x) => x.archetype === name)
    setProfileId(g && g.variants.length === 1 ? g.variants[0].profile_id : '')
  }

  async function run(overrideQuery) {
    const q = overrideQuery ?? query
    setLoading(true); setRes(null); setError(false); setSelected(null); setPins([])
    try {
      const r = await api.recommend({ profile_id: profileId || null, query: q || null, city: city || null, top_k: 5 })
      setRes(r); setRunId((n) => n + 1)
    } catch { setError(true) } finally { setLoading(false) }
  }

  function togglePin(rec) {
    setPins((prev) => {
      if (prev.find((r) => r.hotel_id === rec.hotel_id)) return prev.filter((r) => r.hotel_id !== rec.hotel_id)
      if (prev.length >= 3) return prev
      return [...prev, rec]
    })
  }
  async function openCompare() {
    const need = pins.filter((r) => !cmpData[r.hotel_id])
    const results = await Promise.all(need.map((r) => api.hotel(r.hotel_id).then((d) => [r.hotel_id, d]).catch(() => null)))
    setCmpData((c) => ({ ...c, ...Object.fromEntries(results.filter(Boolean)) }))
    setCmpOpen(true)
  }
  function onListKey(e) {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return
    const rows = [...e.currentTarget.querySelectorAll('.hit')]
    const idx = rows.indexOf(document.activeElement)
    e.preventDefault()
    const next = e.key === 'ArrowDown' ? Math.min(idx + 1, rows.length - 1) : Math.max(idx - 1, 0)
    rows[idx < 0 ? 0 : next]?.focus()
  }

  const archOptions = tree.map((g) => ({ value: g.archetype, label: g.archetype, sublabel: `${g.n} variant${g.n > 1 ? 's' : ''}` }))
  const variantOptions = variants.map((v) => ({ value: v.profile_id, label: v.distinguisher === 'core preferences' ? `${v.profile_id} · standard` : v.distinguisher, sublabel: `profile ${v.profile_id}` }))
  const cityOptions = [{ value: '', label: 'Infer / any' }, ...cities.map((c) => ({ value: c.city, label: c.city, sublabel: `${c.n_hotels} hotels` }))]
  const pinned = (id) => pins.some((r) => r.hotel_id === id)

  return (
    <div>
      <div className="tv-intro">
        <h1>Find the hotel that fits how you travel.</h1>
        <p>Not the highest-rated — the right one for you, chosen from what real guests actually wrote, with the reasons in plain sight.</p>
      </div>

      <div className="console">
        <div className="console-group">
          <div className="picker-row">
            <div className="picker-col">
              <span className="lbl">Who's travelling</span>
              <Select value={archetype} onChange={pickArchetype} options={archOptions} placeholder="Any traveller" ariaLabel="Traveller type" />
            </div>
            {variants.length > 1 && (
              <div className="picker-col">
                <span className="lbl">Which one</span>
                <Select value={profileId} onChange={setProfileId} options={variantOptions} placeholder="Pick a variant" ariaLabel="Variant" />
              </div>
            )}
            <div className="picker-col">
              <span className="lbl">City</span>
              <Select value={city} onChange={setCity} options={cityOptions} placeholder="Infer / any" ariaLabel="City" searchable />
            </div>
          </div>
          {profileDesc && <p className="persona-line">“{profileDesc}”</p>}
        </div>

        <div className="query-row">
          <div className="field">
            <span className="lbl">In your own words</span>
            <input className="uinput" placeholder="a quiet room with great wifi in Tokyo"
              value={query} onChange={(e) => setQuery(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && run()} />
          </div>
          <button className="find" onClick={() => run()} disabled={loading || (!profileId && !query)}>
            {loading ? 'Finding…' : <>Find my shortlist <span className="arw">→</span></>}
          </button>
        </div>

        {res && (
          <>
            <div className="resolved">
              <span>City <b>{res.resolved_city || 'any'}</b></span>
              <span>Budget <b>{res.category_pref || 'open'}</b></span>
              <span>Weighed <b>{res.n_candidates} hotels</b></span>
              {res.hard_constraints?.length > 0 && <span>Must have <b>{res.hard_constraints.join(', ')}</b></span>}
            </div>
            <div className="prio">
              {Object.entries(res.priority).sort((a, b) => b[1] - a[1]).slice(0, 6).map(([a, w]) => (
                <span key={a} className="ptag">{labels[a] || a} <b>{Math.round(w * 100)}%</b></span>
              ))}
            </div>
          </>
        )}
      </div>

      {loading && (
        <ul className="skel" aria-hidden="true">
          {[0, 1, 2, 3, 4].map((i) => (
            <li key={i}><div className="sk" style={{ width: 30, height: 34 }} />
              <div><div className="sk" style={{ width: '52%', height: 22 }} /><div className="sk" style={{ width: '78%', marginTop: 14 }} /></div>
              <div className="sk" style={{ height: 30 }} /></li>
          ))}
        </ul>
      )}

      {!loading && error && (
        <div className="state"><div className="h">Couldn't reach the engine</div>
          <div className="p">The recommendation service isn't responding. Try again in a moment.</div></div>
      )}

      {!loading && !error && !res && (
        <div className="state">
          <div className="h">Tell us who's travelling</div>
          <div className="p">Pick a kind of traveller, add a line about this trip, and we'll rank the hotels that actually fit.</div>
          <div className="chips" style={{ justifyContent: 'center', marginTop: 22 }}>
            {EXAMPLES.map((ex) => (<button key={ex} className="chip" onClick={() => { setQuery(ex); run(ex) }}>“{ex}”</button>))}
          </div>
        </div>
      )}

      {!loading && res?.recommendations?.length === 0 && (
        <div className="state"><div className="h">Nothing clears your must-haves</div>
          <div className="p">No hotels in {res.resolved_city || 'this search'} meet every hard requirement. Loosen a constraint and try again.</div></div>
      )}

      {!loading && res?.recommendations?.length > 0 && (
        <>
          <div className="results-head">
            <span className="t">Your shortlist</span>
            <span className="c">ranked by fit · pick a few to compare</span>
          </div>
          <ul className="hits in" key={runId} onKeyDown={onListKey}>
            {res.recommendations.map((r, i) => (
              <li key={r.hotel_id}>
                <div className={`hit ${selected?.hotel_id === r.hotel_id ? 'sel' : ''}`} role="button" tabIndex={0}
                  style={{ animationDelay: `${i * 55}ms` }} onClick={() => setSelected(r)}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); setSelected(r) } }}>
                  <span className="rank">{r.rank}</span>
                  <div>
                    <div className="nm">{r.hotel_name}</div>
                    <div className="meta">{r.city}<span className="star">·</span>{r.category}</div>
                    <div className="reason">{composeReason(r.why)}</div>
                    <InlineRR star={r.trust.star_rating} experience={r.trust.trust_weighted_rating} />
                  </div>
                  <div className="mreadout">
                    <div className="pct"><MatchPct value={Math.round(r.match_score * 100)} /></div>
                    <div className="track"><div className="fill" style={{ width: `${Math.round(r.match_score * 100)}%` }} /></div>
                    <div className="lab">match</div>
                    <button className={`cmp ${pinned(r.hotel_id) ? 'on' : ''}`} onClick={(e) => { e.stopPropagation(); togglePin(r) }}>
                      {pinned(r.hotel_id) ? '✓ comparing' : '+ compare'}
                    </button>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </>
      )}

      {pins.length > 0 && (
        <div className="cmpbar">
          <span className="cnt">{pins.length} to compare</span>
          <div className="names">
            {pins.map((r) => (
              <span className="cn" key={r.hotel_id}>{r.hotel_name.split(',')[0]}
                <button onClick={() => togglePin(r)} aria-label={`Remove ${r.hotel_name}`}>✕</button>
              </span>
            ))}
          </div>
          <button className="go" disabled={pins.length < 2} onClick={openCompare}>Compare</button>
          <button className="clr" onClick={() => setPins([])}>Clear</button>
        </div>
      )}

      <DetailModal open={!!selected} onClose={() => setSelected(null)} rec={selected}
        priority={res?.priority} profileDesc={res?.profile_description} />
      <CompareModal open={cmpOpen} onClose={() => setCmpOpen(false)} recs={pins} data={cmpData} priority={res?.priority} labels={labels} />
    </div>
  )
}
