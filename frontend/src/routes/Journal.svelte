<script lang="ts">
  import { api, attempt } from '../lib/api.ts'
  import { app, type Entry } from '../lib/app.svelte.ts'
  import Chart from '../lib/Chart.svelte'
  import Icon from '../lib/Icon.svelte'
  import { band } from '../lib/levels.ts'
  import LogSheet from '../lib/LogSheet.svelte'
  import Segments from '../lib/Segments.svelte'
  import { fmtTime, relDay, toDate } from '../lib/text.ts'
  import Verify from '../lib/Verify.svelte'

  type Summary = {
    avg_severity: number | null
    symptoms: { symptom: string; count: number; latest_severity: number; trend: 'improving' | 'worsening' | 'steady' }[]
    daily: { date: string; avg_severity: number }[]
  }
  const TREND = { improving: 'Getting better', worsening: 'Getting worse', steady: 'About the same' }

  let days = $state(30)
  let filter = $state<string | null>(null)
  let summary = $state<Summary | null>(null)
  let entries = $state<Entry[]>([])
  let editing = $state<Entry | null>(null)
  let open = $state(false)

  const load = () =>
    attempt(async () => {
      const only = filter ? '&symptom=' + encodeURIComponent(filter) : ''
      const [s, list] = await Promise.all([api<Summary>('/api/journal/summary?days=' + days), api<{ entries: Entry[] }>(`/api/journal?days=${days}&limit=200${only}`)])
      summary = s
      entries = list.entries
    })
  $effect(() => {
    if (app.user?.is_email_verified) load()
  })

  const mean = (list: number[]) => list.reduce((a, b) => a + b, 0) / list.length
  const byDay = $derived(Object.groupBy(entries, (e) => relDay(toDate(e.recorded_at))))
  // The server's daily averages cover every symptom, so work them out here when one is chosen.
  const points = $derived(
    filter
      ? Object.entries(Object.groupBy(entries, (e) => toDate(e.recorded_at).toLocaleDateString('sv')))
          .map(([date, list]) => ({ date, value: mean(list!.map((e) => e.severity)) }))
          .sort((a, b) => a.date.localeCompare(b.date))
      : (summary?.daily.map((d) => ({ date: d.date, value: d.avg_severity })) ?? []),
  )
  const average = $derived(filter ? (entries.length ? mean(entries.map((e) => e.severity)) : null) : (summary?.avg_severity ?? null))

  function edit(entry: Entry | null) {
    editing = entry
    open = true
  }
</script>

<div class="page" style="--w: 50rem">
  <div class="page-head">
    <h1>Symptom journal</h1>
    <button class="btn gold" disabled={!app.user?.is_email_verified} onclick={() => edit(null)}><Icon name="plus" />Log a symptom</button>
  </div>
  {#if !app.user?.is_email_verified}
    <Verify text="Verify your email to use the journal." />
  {:else if !summary}
    <div class="empty"><div class="spin"></div></div>
  {:else}
    <section class="panel pad stack">
      <div class="page-head">
        <p class="avg"><b class="num">{average?.toFixed(1) ?? '–'}</b><span class="dim">average out of 10{filter ? ` for ${filter.toLowerCase()}` : ''}</span></p>
        <Segments label="Time range" bind:value={days} options={[[7, '7 days'], [30, '30 days'], [90, '90 days']]} />
      </div>
      <Chart {points} {days} label="How bad symptoms were over the last {days} days, from 1 to 10" />
    </section>

    {#if summary.symptoms.length}
      <section>
        <h2 class="sr">Choose a symptom</h2>
        <div class="row">
          {#each summary.symptoms as s}
            <button class="opt sym" aria-pressed={filter === s.symptom} onclick={() => (filter = filter === s.symptom ? null : s.symptom)}>
              {s.symptom}<span class="small">{TREND[s.trend]}, now {s.latest_severity}</span>
            </button>
          {/each}
        </div>
      </section>
    {/if}

    {#each Object.entries(byDay) as [day, list]}
      <section>
        <h2>{day}</h2>
        <div class="panel list">
          {#each list! as e (e.id)}
            <button onclick={() => edit(e)}>
              <span class="score num {band(e.severity)}">{e.severity}</span>
              <span class="grow"><strong>{e.symptom}</strong><span class="small dim note-line">{fmtTime(e.recorded_at)}{e.notes ? `, ${e.notes}` : ''}</span></span>
              <Icon name="chev" />
            </button>
          {/each}
        </div>
      </section>
    {:else}
      <div class="empty"><h2>Nothing logged yet</h2><p>Log a symptom when it changes. One line a day is enough to show your GP a trend.</p></div>
    {/each}
  {/if}
</div>
<LogSheet bind:open entry={editing} suggestions={(filter ? [filter] : (summary?.symptoms.map((s) => s.symptom) ?? [])).slice(0, 5)} saved={load} />

<style>
  .avg { display: flex; align-items: baseline; gap: 0.6rem; }
  .avg b { font-size: 2.6rem; line-height: 1; letter-spacing: -0.02em; }
  .sym { display: grid; line-height: 1.3; }
  .sym .small { font-weight: 400; opacity: 0.9; }
  section > h2 { margin-bottom: 0.5rem; font-size: 1.05rem; }
  .score { width: 2.4rem; height: 2.4rem; display: grid; place-items: center; border-radius: 0.6rem; font-weight: 750; font-size: 1.1rem; color: #0f172a; }
  .low { background: var(--self_care); }
  .mid { background: var(--gp); }
  .high { background: var(--emergency); color: #fff; }
  .note-line { display: block; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>
