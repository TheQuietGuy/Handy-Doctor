<script lang="ts">
  import { band } from './levels.ts'
  import { fmtDate } from './text.ts'
  let { points, days, label }: { points: { date: string; value: number }[]; days: number; label: string } = $props()

  const fmt = (d: Date) => fmtDate(d, { day: 'numeric', month: 'short' })
  let width = $state(600)
  const H = 210
  const [L, R, T, B] = [26, 10, 12, 28]
  const start = $derived(new Date(new Date().setHours(0, 0, 0, 0) - (days - 1) * 864e5))
  const x = (date: string) => L + ((+new Date(date + 'T00:00') - +start) / 864e5 / (days - 1)) * (width - L - R)
  const y = (v: number) => T + (1 - (v - 1) / 9) * (H - T - B)
  const shown = $derived(points.filter((p) => new Date(p.date + 'T00:00') >= start))
</script>

<figure bind:clientWidth={width}>
  <svg {width} height={H} role="img" aria-label="{label}. {shown.map((p) => `${fmt(new Date(p.date))}: ${p.value.toFixed(1)}`).join(', ') || 'No entries yet'}">
    {#each [1, 5, 10] as v}<line x1={L} x2={width - R} y1={y(v)} y2={y(v)} /><text x="0" y={y(v) + 4}>{v}</text>{/each}
    <text x={L} y={H - 6}>{fmt(start)}</text><text x={width - R} y={H - 6} text-anchor="end">Today</text>
    {#if shown.length > 1}<polyline points={shown.map((p) => `${x(p.date)},${y(p.value)}`).join(' ')} />{/if}
    {#each shown as p (p.date)}<circle class={band(p.value)} cx={x(p.date)} cy={y(p.value)} r="6"><title>{fmt(new Date(p.date))}: {p.value.toFixed(1)} out of 10</title></circle>{/each}
  </svg>
</figure>

<style>
  figure { contain: inline-size; } /* the drawing follows the page width, never the other way round */
  svg { display: block; }
  line { stroke: var(--line); }
  text { fill: var(--ink-2); font-size: 13px; }
  polyline { fill: none; stroke: var(--gold); stroke-width: 2.5; stroke-linejoin: round; stroke-linecap: round; }
  circle { stroke: var(--surface); stroke-width: 2; }
  .low { fill: #1f9d6d; }
  .mid { fill: #d98a00; }
  .high { fill: #d23b41; }
</style>
