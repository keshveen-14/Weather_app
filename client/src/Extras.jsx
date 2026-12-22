import { useEffect, useState } from 'react'
import { ExternalLink } from 'lucide-react'
import { api } from './lib.js'

export default function Extras({ place, name }) {
  const [about, setAbout] = useState(null)
  const query = `${place.name} ${place.country}`.trim()

  useEffect(() => {
    let live = true
    api.about(query)
      .then((a) => live && setAbout(a))
      .catch(() => live && setAbout({ found: false, failed: true }))
    return () => { live = false }
  }, [query])

  const d = 0.12
  const bbox = [place.lon - d, place.lat - d * 0.6, place.lon + d, place.lat + d * 0.6].join('%2C')
  const mapSrc = `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${place.lat}%2C${place.lon}`

  return (
    <section className="band extras" aria-labelledby="ex-title">
      <h2 id="ex-title">Around {place.name}</h2>
      <div className="extras-grid">
        <figure className="map">
          <iframe title={`Map of ${name}`} src={mapSrc} loading="lazy" />
          <figcaption>
            <a href={`https://www.openstreetmap.org/?mlat=${place.lat}&mlon=${place.lon}#map=12/${place.lat}/${place.lon}`} target="_blank" rel="noreferrer">
              Open larger map<ExternalLink size={14} aria-hidden="true" />
            </a>
          </figcaption>
        </figure>
        <div className="about">
          <h3>About this place</h3>
          {!about && <p className="muted">Loading summary…</p>}
          {about?.found && (
            <>
              {about.image && <img src={about.image} alt="" loading="lazy" />}
              <p>{about.extract}</p>
              <a href={about.url} target="_blank" rel="noreferrer">Read more on Wikipedia<ExternalLink size={14} aria-hidden="true" /></a>
            </>
          )}
          {about && !about.found && (
            <p className="muted">{about.failed ? 'The summary could not be loaded right now.' : 'No Wikipedia summary was found for this place.'}</p>
          )}
        </div>
      </div>
    </section>
  )
}
