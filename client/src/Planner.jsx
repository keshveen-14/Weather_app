import { useEffect, useRef, useState } from 'react'
import { Pencil, Trash2, Download, Save, X, TriangleAlert, Sun } from 'lucide-react'
import { api, shortDate, temp, describe } from './lib.js'

const avg = (a) => a.reduce((s, n) => s + n, 0) / a.length

function TripSummary({ r, unit }) {
  const t = r.temps
  const warm = t.reduce((a, b) => (b.max > a.max ? b : a))
  const cold = t.reduce((a, b) => (b.min < a.min ? b : a))
  const hi = t.map((d) => temp(d.max, unit))
  const lo = t.map((d) => temp(d.min, unit))
  const top = Math.max(...hi), bot = Math.min(...lo)
  const W = 600, H = 130, padX = 14, padY = 16
  const x = (i) => (t.length === 1 ? W / 2 : padX + (i * (W - padX * 2)) / (t.length - 1))
  const y = (v) => padY + ((top - v) * (H - padY * 2)) / Math.max(top - bot, 1)
  const line = (vals) => vals.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join(' ')
  const label = `High and low temperatures from ${shortDate(r.start_date)} to ${shortDate(r.end_date)}. Average high ${Math.round(avg(hi))} degrees, average low ${Math.round(avg(lo))} degrees.`
  return (
    <div className="trip">
      <dl className="trip-stats">
        <div><dt>Average high</dt><dd>{Math.round(avg(hi))}°</dd></div>
        <div><dt>Average low</dt><dd>{Math.round(avg(lo))}°</dd></div>
        <div><dt>Warmest day</dt><dd>{temp(warm.max, unit)}°<span>{shortDate(warm.date)}</span></dd></div>
        <div><dt>Coldest night</dt><dd>{temp(cold.min, unit)}°<span>{shortDate(cold.date)}</span></dd></div>
      </dl>
      <figure className="trip-chart">
        <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={label} preserveAspectRatio="none">
          <path d={line(hi)} className="ln hot" />
          <path d={line(lo)} className="ln cold" />
          {t.length <= 16 && hi.map((v, i) => <circle key={'h' + i} cx={x(i)} cy={y(v)} r="3.5" className="dot hot" />)}
          {t.length <= 16 && lo.map((v, i) => <circle key={'l' + i} cx={x(i)} cy={y(v)} r="3.5" className="dot cold" />)}
        </svg>
        <figcaption>
          <span className="key hot">High</span><span className="key cold">Low</span>
          <span className="range">{shortDate(r.start_date)} to {shortDate(r.end_date)}, in °{unit}</span>
        </figcaption>
      </figure>
    </div>
  )
}

const iso = (d) => d.toISOString().slice(0, 10)
const addDays = (n) => iso(new Date(Date.now() + n * 86400000))
const FORMATS = [['json', 'JSON'], ['csv', 'CSV'], ['xml', 'XML'], ['md', 'Markdown'], ['pdf', 'PDF']]

export default function Planner({ unit, onOpen }) {
  const blank = { location: '', start_date: addDays(0), end_date: addDays(4), note: '' }
  const [rows, setRows] = useState(null)
  const [form, setForm] = useState(blank)
  const [editing, setEditing] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [confirmId, setConfirmId] = useState(null)
  const [open, setOpen] = useState(null)
  const formRef = useRef(null)

  const load = () => api.records().then(setRows).catch((e) => { setRows([]); setError(e.message) })
  useEffect(() => { load() }, [])

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setNotice('')
    if (!form.location.trim()) return setError('Enter a location for this trip.')
    setBusy(true)
    try {
      if (editing) {
        await api.updateRecord(editing, form)
        setNotice('Changes saved. Temperatures were refreshed for the new place and dates.')
      } else {
        await api.createRecord(form)
        setNotice('Saved. The daily temperatures for that range are stored below.')
      }
      setEditing(null)
      setForm({ ...blank, location: '' })
      await load()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const edit = (r) => {
    setEditing(r.id)
    setForm({ location: r.query, start_date: r.start_date, end_date: r.end_date, note: r.note })
    setError('')
    setNotice('')
    formRef.current?.scrollIntoView({ block: 'center' })
  }

  const cancel = () => { setEditing(null); setForm({ ...blank, location: '' }); setError('') }

  const remove = async (id) => {
    try {
      await api.deleteRecord(id)
      setConfirmId(null)
      if (editing === id) cancel()
      setNotice('Record deleted.')
      await load()
    } catch (err) {
      setError(err.message)
      setConfirmId(null)
      load()
    }
  }

  return (
    <section className="band planner" aria-labelledby="pl-title">
      <h2 id="pl-title">Trip weather planner</h2>
      <p className="lead">
        Save a place and a date range to keep its daily temperatures: past dates use historical records, upcoming dates
        use the forecast (up to 15 days ahead, 31 days per search).
      </p>

      <form className="plan-form" onSubmit={submit} ref={formRef} noValidate>
        <h3>{editing ? `Edit record ${editing}` : 'Save a new trip'}</h3>
        <div className="grid4">
          <div className="field">
            <label htmlFor="pl-loc">Location</label>
            <input id="pl-loc" value={form.location} onChange={set('location')} maxLength={120} autoComplete="off" placeholder="e.g. Lisbon or 38.72, -9.14" />
          </div>
          <div className="field">
            <label htmlFor="pl-start">Start date</label>
            <input id="pl-start" type="date" value={form.start_date} onChange={set('start_date')} min="1950-01-01" max={addDays(15)} />
          </div>
          <div className="field">
            <label htmlFor="pl-end">End date</label>
            <input id="pl-end" type="date" value={form.end_date} onChange={set('end_date')} min="1950-01-01" max={addDays(15)} />
          </div>
          <div className="field">
            <label htmlFor="pl-note">Note (optional)</label>
            <input id="pl-note" value={form.note} onChange={set('note')} maxLength={300} placeholder="e.g. Anniversary trip" />
          </div>
        </div>
        <div className="actions">
          <button className="btn primary" type="submit" disabled={busy}>
            <Save size={18} aria-hidden="true" />{busy ? 'Saving…' : editing ? 'Save changes' : 'Save trip'}
          </button>
          {editing && <button className="btn ghost" type="button" onClick={cancel}><X size={18} aria-hidden="true" />Cancel</button>}
        </div>
        <div aria-live="polite">
          {error && <p className="alert" role="alert"><TriangleAlert size={18} aria-hidden="true" />{error}</p>}
          {notice && !error && <p className="ok">{notice}</p>}
        </div>
      </form>

      <div className="saved-head">
        <h3>Saved trips{rows ? ` (${rows.length})` : ''}</h3>
        <div className="export" role="group" aria-label="Export all records">
          <span>Export:</span>
          {FORMATS.map(([f, label]) => (
            <a key={f} className="btn small ghost" href={`/api/records/export?format=${f}`} download>
              <Download size={14} aria-hidden="true" />{label}
            </a>
          ))}
        </div>
      </div>

      {!rows && <p className="muted">Loading saved trips…</p>}
      {rows && !rows.length && (
        <p className="empty-note">Nothing saved yet. Add a place and dates above and the temperatures will be stored here.</p>
      )}
      <ul className="records">
        {rows?.map((r) => (
          <li key={r.id} className="record">
            <div className="rec-head">
              <div>
                <h4>{[...new Set([r.name, r.region, r.country].filter(Boolean))].join(', ')}</h4>
                <p className="muted">{shortDate(r.start_date)} to {shortDate(r.end_date)}{r.note && ` · ${r.note}`}</p>
              </div>
              <div className="rec-actions">
                <button className="btn small primary" onClick={() => onOpen(r.query)} aria-label={`Show live weather for ${r.name}`}>
                  <Sun size={14} aria-hidden="true" />Live weather
                </button>
                <button className="btn small ghost" onClick={() => setOpen(open === r.id ? null : r.id)} aria-expanded={open === r.id}>
                  {open === r.id ? 'Hide days' : `Day by day (${r.temps.length})`}
                </button>
                <button className="btn small ghost" onClick={() => edit(r)} aria-label={`Edit trip to ${r.name}`}><Pencil size={14} aria-hidden="true" />Edit</button>
                {confirmId === r.id ? (
                  <>
                    <button className="btn small danger" onClick={() => remove(r.id)}>Delete for good</button>
                    <button className="btn small ghost" onClick={() => setConfirmId(null)}>Keep</button>
                  </>
                ) : (
                  <button className="btn small ghost" onClick={() => setConfirmId(r.id)} aria-label={`Delete trip to ${r.name}`}><Trash2 size={14} aria-hidden="true" />Delete</button>
                )}
              </div>
            </div>
            <TripSummary r={r} unit={unit} />
            {open === r.id && (
              <div className="table-wrap">
                <table>
                  <thead><tr><th scope="col">Date</th><th scope="col">Conditions</th><th scope="col">High</th><th scope="col">Low</th></tr></thead>
                  <tbody>
                    {r.temps.map((t) => (
                      <tr key={t.date}>
                        <td>{shortDate(t.date)}</td><td>{describe(t.code).label}</td><td>{temp(t.max, unit)}°{unit}</td><td>{temp(t.min, unit)}°{unit}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
