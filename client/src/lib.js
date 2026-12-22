import {
  Sun, Moon, CloudSun, CloudMoon, Cloud, CloudFog, CloudDrizzle, CloudRain, CloudSnow, CloudLightning,
} from 'lucide-react'

export function describe(code, isDay = true) {
  if (code === 0) return { label: 'Clear sky', Icon: isDay ? Sun : Moon, sky: isDay ? 'clear-day' : 'clear-night' }
  if (code === 1) return { label: 'Mostly clear', Icon: isDay ? CloudSun : CloudMoon, sky: isDay ? 'clear-day' : 'clear-night' }
  if (code === 2) return { label: 'Partly cloudy', Icon: isDay ? CloudSun : CloudMoon, sky: 'cloudy' }
  if (code === 3) return { label: 'Overcast', Icon: Cloud, sky: 'cloudy' }
  if (code === 45 || code === 48) return { label: 'Fog', Icon: CloudFog, sky: 'fog' }
  if (code >= 51 && code <= 57) return { label: 'Drizzle', Icon: CloudDrizzle, sky: 'rain' }
  if ((code >= 61 && code <= 67) || (code >= 80 && code <= 82)) return { label: code >= 80 ? 'Rain showers' : 'Rain', Icon: CloudRain, sky: 'rain' }
  if ((code >= 71 && code <= 77) || code === 85 || code === 86) return { label: 'Snow', Icon: CloudSnow, sky: 'snow' }
  if (code >= 95) return { label: 'Thunderstorm', Icon: CloudLightning, sky: 'storm' }
  return { label: 'Unknown', Icon: Cloud, sky: 'cloudy' }
}

export const toF = (c) => (c * 9) / 5 + 32
export const temp = (c, unit) => Math.round(unit === 'F' ? toF(c) : c)
export const speed = (kmh, unit) => Math.round(unit === 'F' ? kmh * 0.621371 : kmh)
export const speedUnit = (unit) => (unit === 'F' ? 'mph' : 'km/h')

const COMPASS = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW']
export const compass = (deg) => COMPASS[Math.round(deg / 45) % 8]

// Times arrive in the place's own time with no offset, so they are read as UTC to avoid
// shifting them into the viewer's time zone.
const asLocal = (s) => new Date(s.length === 10 ? s + 'T12:00:00Z' : s + 'Z')
export const clock = (s) => asLocal(s).toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'UTC' })
export const longDate = (s) => asLocal(s).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', timeZone: 'UTC' })
export const weekday = (s, i) => (i === 0 ? 'Today' : asLocal(s).toLocaleDateString('en-US', { weekday: 'short', timeZone: 'UTC' }))
export const shortDate = (s) => asLocal(s).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: 'UTC' })

export function uvLabel(uv) {
  if (uv < 3) return 'Low'
  if (uv < 6) return 'Moderate'
  if (uv < 8) return 'High'
  return uv < 11 ? 'Very high' : 'Extreme'
}

export function packingTip(w) {
  const { current: c, daily } = w
  const today = daily[0]
  const parts = []
  if (c.temp <= 0) parts.push('Heavy coat, gloves and a hat')
  else if (c.temp < 10) parts.push('A warm jacket')
  else if (c.temp < 18) parts.push('A light jacket or sweater')
  else if (c.temp < 27) parts.push('Light layers')
  else parts.push('Light, breathable clothes and water')
  if (today.rainChance >= 50) parts.push('an umbrella (rain is likely)')
  else if (today.rainChance >= 30) parts.push('a compact umbrella just in case')
  if (today.uv >= 6) parts.push('sunscreen and sunglasses')
  if (today.wind >= 35) parts.push('a wind-proof outer layer')
  return parts.join(', ').replace(/^./, (s) => s.toUpperCase()) + '.'
}

async function request(path, options) {
  let res
  try {
    res = await fetch('/api' + path, options)
  } catch {
    throw new Error('Cannot reach the app server. Make sure it is running, then try again.')
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status}).`)
  return data
}

const json = (method, body) => ({ method, headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) })

export const api = {
  search: (q) => request('/search?q=' + encodeURIComponent(q)),
  about: (q) => request('/about?q=' + encodeURIComponent(q)),
  records: () => request('/records'),
  createRecord: (b) => request('/records', json('POST', b)),
  updateRecord: (id, b) => request('/records/' + id, json('PUT', b)),
  deleteRecord: (id) => request('/records/' + id, { method: 'DELETE' }),
}
