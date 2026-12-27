// Leaflet is the biggest piece of the app, so it loads only once there is something to show.
import 'leaflet/dist/leaflet.css'
import L from 'leaflet'
import type { Place } from './care.ts'
import { reduced } from './spring.ts'

export function createMap(el: HTMLElement, onPick: (id: string) => void) {
  const map = L.map(el, { scrollWheelZoom: false })
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' }).addTo(map)
  const layer = L.layerGroup().addTo(map)
  let markers = new Map<string, L.Marker>()
  const pin = (cls: string, size: number) => L.divIcon({ className: 'pin ' + cls, iconSize: [size, size] })

  return {
    show(lat: number, lng: number, places: Place[]) {
      layer.clearLayers()
      L.marker([lat, lng], { icon: pin('you', 18), title: 'You are here', keyboard: false, zIndexOffset: 1000 }).addTo(layer)
      markers = new Map(
        places.map((p) => [p.id, L.marker([p.lat, p.lng], { icon: pin(p.kind, 24), title: p.name, alt: p.name }).on('click', () => onPick(p.id)).addTo(layer)]),
      )
      const near = places.slice(0, 8).map((p) => [p.lat, p.lng] as [number, number])
      if (near.length) map.fitBounds(L.latLngBounds([[lat, lng], ...near]).pad(0.15), { animate: false })
      else map.setView([lat, lng], 13)
    },
    focus(p: Place) {
      map.setView([p.lat, p.lng], 15, { animate: !reduced() })
      for (const [id, m] of markers) m.getElement()?.classList.toggle('on', id === p.id)
    },
    remove: () => map.remove(),
  }
}
