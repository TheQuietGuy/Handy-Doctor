import type { Kind } from './levels.ts'

export type Place = { id: string; name: string; kind: Kind; lat: number; lng: number; km: number; address: string; phone: string; hours: string }
type Tags = Record<string, string>
type Raw = { type: string; id: number; lat?: number; lon?: number; center?: { lat: number; lon: number }; tags?: Tags }

export function km(aLat: number, aLng: number, bLat: number, bLng: number) {
  const r = Math.PI / 180
  const h = Math.sin(((bLat - aLat) * r) / 2) ** 2 + Math.cos(aLat * r) * Math.cos(bLat * r) * Math.sin(((bLng - aLng) * r) / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}

/** Turn OpenStreetMap results into a list, nearest first, without repeats. */
export function toPlaces(raw: Raw[], lat: number, lng: number): Place[] {
  const seen = new Set<string>()
  const out: Place[] = []
  for (const e of raw) {
    const t = e.tags ?? {}
    const at = e.center ?? (e.lat != null && e.lon != null ? { lat: e.lat, lon: e.lon } : null)
    if (!t.name || !at) continue
    const kind: Kind = t.amenity === 'hospital' ? (t.emergency === 'yes' ? 'ae' : 'hosp') : t.amenity === 'pharmacy' ? 'pharm' : 'gp'
    // Chains share a name, so only the same name at the same spot is a repeat.
    const key = `${kind}${t.name.toLowerCase()}${at.lat.toFixed(3)}${at.lon.toFixed(3)}`
    if (seen.has(key)) continue
    seen.add(key)
    out.push({
      id: e.type + e.id, name: t.name, kind, lat: at.lat, lng: at.lon, km: km(lat, lng, at.lat, at.lon),
      address: [[t['addr:housenumber'], t['addr:street']].filter(Boolean).join(' '), t['addr:postcode']].filter(Boolean).join(', '),
      phone: t.phone ?? t['contact:phone'] ?? '', hours: t.opening_hours ?? '',
    })
  }
  return out.sort((a, b) => a.km - b.km)
}

/** shortcut: the free Overpass server has no uptime promise, use the NHS Service Search API before launch. */
export async function search(lat: number, lng: number): Promise<Place[]> {
  for (const r of [8000, 25000]) {
    const near = (kind: string, max: number) => `nwr["amenity"="${kind}"](around:${Math.min(r, max)},${lat},${lng});`
    const body = new URLSearchParams({ data: `[out:json][timeout:12];(${near('hospital', 25000)}${near('pharmacy', 5000)}${near('doctors', 6000)});out center tags 200;` })
    const res = await fetch('https://overpass-api.de/api/interpreter', { method: 'POST', body, signal: AbortSignal.timeout(14000) })
    if (!res.ok) throw new Error('busy')
    const places = toPlaces((await res.json()).elements, lat, lng)
    if (r === 25000 || places.some((p) => p.kind === 'ae')) return places
  }
  return []
}
