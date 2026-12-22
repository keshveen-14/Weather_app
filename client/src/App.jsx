import { useCallback, useEffect, useState } from 'react'
import {
  Search, LocateFixed, Droplets, Wind, Sun, Sunrise, Sunset, Gauge, Umbrella, Shirt, TriangleAlert, Thermometer,
} from 'lucide-react'
import {
  api, clock, compass, describe, longDate, packingTip, speed, speedUnit, temp, uvLabel, weekday,
} from './lib.js'
import Planner from './Planner.jsx'
import Extras from './Extras.jsx'

const EXAMPLES = [
  ['Tokyo', 'a city'],
  ['10001', 'a postal code'],
  ['Eiffel Tower', 'a landmark'],
  ['-33.87, 151.21', 'coordinates'],
]

const PM_ACCELERATOR =
  'The Product Manager Accelerator Program is designed to support PM professionals through every stage of their ' +
  'careers. From students looking for entry-level jobs to Directors looking to take on a leadership role, the ' +
  'program has helped hundreds of students fulfil their career aspirations. Its services include PMA Pro (a job ' +
  'hunting program with mock interviews and referrals), an AI PM Bootcamp, PMA Power Skills for existing product ' +
  'managers, PMA Leader for Director and executive paths, and 1:1 resume review. Based in Boston, MA. ' +
  'Learn more at pmaccelerator.io.'

const store = {
  get: (k, d) => { try { return localStorage.getItem(k) ?? d } catch { return d } },
  set: (k, v) => { try { localStorage.setItem(k, v) } catch { /* storage can be blocked */ } },
}

export default function App() {
  const [unit, setUnit] = useState(() => (store.get('unit', 'C') === 'F' ? 'F' : 'C'))
  const [query, setQuery] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [runId, setRunId] = useState(0)

  const run = useCallback(async (q) => {
    setLoading(true)
    setError('')
    try {
      const r = await api.search(q)
      setResult(r)
      setRunId((n) => n + 1)
      store.set('last', q)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    const last = store.get('last', '')
    if (last) { setQuery(last.includes(',') && /^-?\d/.test(last) ? '' : last); run(last) }
  }, [run])

  const submit = (e) => {
    e.preventDefault()
    if (!query.trim()) return setError('Type a place first: a city, postal code, landmark or coordinates.')
    run(query)
  }

  const locate = () => {
    if (!navigator.geolocation) return setError('This browser cannot share your location. Search for a place instead.')
    setLoading(true)
    setError('')
    navigator.geolocation.getCurrentPosition(
      (p) => { setQuery(''); run(`${p.coords.latitude.toFixed(4)}, ${p.coords.longitude.toFixed(4)}`) },
      (err) => {
        setLoading(false)
        setError(err.code === 1
          ? 'Location access is blocked. Allow it in your browser settings, or search for a place instead.'
          : 'Your location could not be found. Search for a place instead.')
      },
      { timeout: 10000, maximumAge: 300000 }
    )
  }

  const w = result?.weather
  const place = result?.place
  const now = w && describe(w.current.code, w.current.isDay)
  const sky = now ? now.sky : 'clear-day'
  const placeName = place && [...new Set([place.name, place.region, place.country].filter(Boolean))].join(', ')

  return (
    <div className="page" data-sky={sky}>
      <header className="top">
        <div className="brand"><span className="brand-dot" aria-hidden="true" />Skyward</div>
        <div className="unit" role="group" aria-label="Temperature unit">
          {['C', 'F'].map((u) => (
            <button key={u} type="button" aria-pressed={unit === u} onClick={() => { setUnit(u); store.set('unit', u) }}>
              °{u}
            </button>
          ))}
        </div>
      </header>

      <section className="hero" aria-labelledby="place-title">
        <form className="search" onSubmit={submit} role="search">
          <label htmlFor="q" className="sr">Search for a place</label>
          <div className="search-field">
            <Search size={20} aria-hidden="true" />
            <input
              id="q" value={query} onChange={(e) => setQuery(e.target.value)} onFocus={(e) => e.target.select()} autoComplete="off" maxLength={120}
              placeholder="City, postal code, landmark or coordinates"
              aria-describedby={error ? 'search-error' : undefined}
            />
          </div>
          <button className="btn primary" type="submit" disabled={loading}>{loading ? 'Searching…' : 'Get weather'}</button>
          <button className="btn ghost" type="button" onClick={locate} disabled={loading}>
            <LocateFixed size={18} aria-hidden="true" />Use my location
          </button>
        </form>

        <div aria-live="polite">
          {error && (
            <p className="alert" id="search-error" role="alert"><TriangleAlert size={18} aria-hidden="true" />{error}</p>
          )}
        </div>

        {!w && (
          <div className="empty">
            <h1 id="place-title">Check the sky before you go</h1>
            <p>Search anywhere on Earth and see what it is like there right now, plus the next four days.</p>
            <ul className="chips" aria-label="Examples to try">
              {EXAMPLES.map(([q, kind]) => (
                <li key={q}><button type="button" onClick={() => { setQuery(q); run(q) }}>{q}<span> ({kind})</span></button></li>
              ))}
            </ul>
          </div>
        )}

        {w && (
          <div className="now" key={runId}>
            <div className="now-main">
              <h1 id="place-title">{placeName}</h1>
              <p className="when">{longDate(w.current.time)}, {clock(w.current.time)} local time</p>
              <div className="temp-row">
                <now.Icon className="big-icon" size={84} strokeWidth={1.4} aria-hidden="true" />
                <p className="temp"><span className="sr">{temp(w.current.temp, unit)} degrees, </span>
                  <span aria-hidden="true">{temp(w.current.temp, unit)}°</span></p>
              </div>
              <p className="cond">{now.label}<span>, feels like {temp(w.current.feelsLike, unit)}°</span></p>
            </div>
            <dl className="facts">
              <Fact Icon={Droplets} k="Humidity" v={`${w.current.humidity}%`} />
              <Fact Icon={Wind} k="Wind" v={`${speed(w.current.windSpeed, unit)} ${speedUnit(unit)} ${compass(w.current.windDir)}`} />
              <Fact Icon={Umbrella} k="Rain chance today" v={`${w.daily[0].rainChance ?? 0}%`} />
              <Fact Icon={Sun} k="UV index" v={`${Math.round(w.current.uvToday)} (${uvLabel(w.current.uvToday)})`} />
              <Fact Icon={Sunrise} k="Sunrise" v={clock(w.current.sunrise)} />
              <Fact Icon={Sunset} k="Sunset" v={clock(w.current.sunset)} />
              <Fact Icon={Gauge} k="Pressure" v={`${Math.round(w.current.pressure)} hPa`} />
              <Fact Icon={Thermometer} k="Today" v={`${temp(w.daily[0].min, unit)}° to ${temp(w.daily[0].max, unit)}°`} />
            </dl>
          </div>
        )}
      </section>

      <main>
        {w && (
          <>
            <section className="band" aria-labelledby="fc-title">
              <h2 id="fc-title">Next 5 days</h2>
              <ol className="forecast">
                {w.daily.map((d, i) => {
                  const { Icon, label } = describe(d.code, true)
                  return (
                    <li key={d.date} className="day">
                      <p className="day-name">{weekday(d.date, i)}</p>
                      <Icon size={34} strokeWidth={1.5} aria-hidden="true" />
                      <p className="day-label">{label}</p>
                      <p className="day-temps"><b>{temp(d.max, unit)}°</b> <span>{temp(d.min, unit)}°</span></p>
                      <p className="day-rain"><Droplets size={14} aria-hidden="true" />{d.rainChance ?? 0}%</p>
                    </li>
                  )
                })}
              </ol>
              <p className="tip"><Shirt size={20} aria-hidden="true" /><span><b>What to pack for today.</b> {packingTip(w)}</span></p>
            </section>
            <Extras key={placeName} place={place} name={placeName} />
          </>
        )}
        <Planner unit={unit} onOpen={(q) => { setQuery(q); run(q); window.scrollTo({ top: 0, behavior: 'smooth' }) }} />
      </main>

      <footer className="foot">
        <p><b>Built by Keshveen Kaur.</b> Weather data from Open-Meteo; place search from Open-Meteo and OpenStreetMap.</p>
        <p>
          <b>About PM Accelerator.</b> {PM_ACCELERATOR}
        </p>
      </footer>
    </div>
  )
}

function Fact({ Icon, k, v }) {
  return (
    <div className="fact">
      <dt><Icon size={16} aria-hidden="true" />{k}</dt>
      <dd>{v}</dd>
    </div>
  )
}
