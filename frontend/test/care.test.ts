import assert from 'node:assert/strict'
import { test } from 'node:test'
import { toPlaces } from '../src/lib/care.ts'

test('places are nearest first, keep chain branches, and drop repeats and unnamed ones', () => {
  const p = (id: number, lat: number, tags: Record<string, string>) => ({ type: 'node', id, lat, lon: -1.5, tags: { amenity: 'pharmacy', ...tags } })
  const out = toPlaces([p(1, 53.9, { name: 'Boots' }), p(2, 53.8, { name: 'Boots' }), p(3, 53.8, { name: 'boots' }), p(4, 53.8, {}), { type: 'way', id: 5, center: { lat: 53.81, lon: -1.5 }, tags: { amenity: 'hospital', emergency: 'yes', name: 'St X' } }], 53.8, -1.5)
  assert.deepEqual(out.map((x) => [x.id, x.kind]), [['node2', 'pharm'], ['way5', 'ae'], ['node1', 'pharm']])
  assert.ok(Math.abs(out[2].km - 11.1) < 0.1)
})
