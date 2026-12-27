<script lang="ts">
  // Printed page in the order clinicians use to hand over: situation, background, assessment, request.
  import { app, type Entry, type Session } from './app.svelte.ts'
  import { DURATIONS, LEVELS, SEVERITIES } from './levels.ts'
  import { ageFrom, ageText, fmtDate, fmtTime } from './text.ts'

  let { session, journal }: { session: Session; journal: Entry[] } = $props()

  const said = $derived(session.messages.filter((m) => m.role === 'user'))
  const ctx = $derived(said.find((m) => m.context)?.context)
  const signs = $derived(said.flatMap((m) => m.answers))
  const last = $derived(session.messages.findLast((m) => m.care_level))
  const age = $derived(ctx?.age_years ?? (!ctx || ctx.who === 'me' ? ageFrom(app.user?.date_of_birth) : null))
  const label = <T extends object>(o: T, k?: string) => o[k as keyof T] as string | undefined
  const facts = $derived(
    [label(DURATIONS, ctx?.duration) && `Going on for: ${label(DURATIONS, ctx?.duration)}`, label(SEVERITIES, ctx?.severity) && `How bad: ${label(SEVERITIES, ctx?.severity)}`].filter(Boolean),
  )
</script>

<!-- Printed on its own, so it has to sit next to the app, not inside it. -->
<div class="print" {@attach (el) => document.getElementById('app')!.append(el)}>
  <h1>Symptom summary for my GP</h1>
  <p>
    {#if !ctx || ctx.who === 'me'}{app.user?.full_name}{:else}{ctx.who === 'child' ? 'My child' : 'Someone I care for'} (written by {app.user?.full_name}){/if}{age != null ? `, ${ageText(age)}` : ''}.
    Prepared {new Date().toLocaleString('en-GB', { dateStyle: 'long', timeStyle: 'short' })}.
  </p>

  <h2>What's happening</h2>
  {#each said as m}<p><b>{fmtDate(m.created_at, { day: 'numeric', month: 'short' })}, {fmtTime(m.created_at)}:</b> {m.content}</p>{/each}
  {#if facts.length}<p>{facts.join('. ')}.</p>{/if}

  <h2>Background</h2>
  <p>{ctx?.background ? `Medicines, allergies and conditions: ${ctx.background}` : 'Medicines, allergies and conditions: none given.'}</p>

  <h2>Warning signs asked about</h2>
  {#each [['yes', 'Yes'], ['unsure', 'Not sure'], ['no', 'No']] as [a, text]}
    {#if signs.some((s) => s.answer === a)}<p><b>{text}:</b></p><ul>{#each signs.filter((s) => s.answer === a) as s}<li>{s.text}</li>{/each}</ul>{/if}
  {/each}
  {#if !signs.length}<p>None were asked.</p>{/if}

  {#if last?.care_level}
    <h2>Advice HandyDoctor gave</h2>
    <p>{LEVELS[last.care_level].label}. {last.reasons.map((r) => r.reason).join(' ')}</p>
  {/if}

  {#if journal.length}
    <h2>Symptom journal, last 14 days</h2>
    <table>
      <thead><tr><th>When</th><th>Symptom</th><th>Out of 10</th><th>Notes</th></tr></thead>
      <tbody>{#each journal as e}<tr><td>{fmtDate(e.recorded_at, { day: 'numeric', month: 'short' })}, {fmtTime(e.recorded_at)}</td><td>{e.symptom}</td><td>{e.severity}</td><td>{e.notes ?? ''}</td></tr>{/each}</tbody>
    </table>
  {/if}

  <h2>What I'd like from this appointment</h2>
  <div class="lines"></div>
  <p class="foot">Written from the patient's own answers. HandyDoctor gives general information, not a diagnosis.</p>
</div>

<style>
  .print { display: none; }
  @media print {
    .print { display: block; font-size: 11pt; line-height: 1.4; color: #000; }
    h1 { font-size: 18pt; margin-bottom: 4pt; }
    h2 { font-size: 12.5pt; margin: 14pt 0 3pt; break-after: avoid; }
    p { margin: 0 0 3pt; }
    ul { margin: 0 0 4pt; }
    th, td { text-align: left; vertical-align: top; padding: 3pt 8pt 3pt 0; border-bottom: 0.5pt solid #999; }
    tr { break-inside: avoid; }
    .lines { height: 54pt; border: 0.75pt solid #999; }
    .foot { margin-top: 12pt; font-size: 9pt; }
  }
</style>
