export const API = 'http://127.0.0.1:8020'

async function j(path, opts) {
  const r = await fetch(API + path, opts)
  if (!r.ok) throw new Error(`${path} -> ${r.status}`)
  return r.json()
}

export const api = {
  meta: () => j('/api/meta'),
  profiles: () => j('/api/profiles'),
  personas: () => j('/api/personas'),
  cities: () => j('/api/cities'),
  hotels: (city) => j('/api/hotels' + (city ? `?city=${encodeURIComponent(city)}` : '')),
  hotel: (id) => j(`/api/hotel/${id}`),
  recommend: (body) => j('/api/recommend', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }),
  summarize: (recommendation, profile_description) => j('/api/summarize', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ recommendation, profile_description }),
  }),
}
