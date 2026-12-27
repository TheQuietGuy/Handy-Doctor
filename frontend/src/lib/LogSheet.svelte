<script lang="ts">
  import { api } from './api.ts'
  import { toast, type Entry } from './app.svelte.ts'
  import { band } from './levels.ts'
  import Sheet from './Sheet.svelte'
  import { toDate } from './text.ts'

  let { open = $bindable(false), entry, suggestions, saved }: { open?: boolean; entry: Entry | null; suggestions: string[]; saved: () => void } = $props()

  const local = (d: Date) => new Date(+d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 16)
  let symptom = $state('')
  let severity = $state(5)
  let notes = $state('')
  let when = $state('')
  let error = $state('')
  let busy = $state(false)
  let sure = $state(false)

  $effect(() => {
    if (!open) return
    symptom = entry?.symptom ?? ''
    severity = entry?.severity ?? 5
    notes = entry?.notes ?? ''
    when = local(entry ? toDate(entry.recorded_at) : new Date())
    error = ''
    sure = false
  })

  async function run(fn: () => Promise<unknown>, message: string) {
    busy = true
    error = ''
    try {
      await fn()
      open = false
      toast(message)
      saved()
    } catch (e) {
      error = (e as Error).message
    }
    busy = false
  }
  function save() {
    const at = when ? new Date(when) : new Date()
    if (+at > Date.now() + 5 * 6e4) return (error = "The time can't be in the future.")
    run(
      () => api('/api/journal' + (entry ? '/' + entry.id : ''), { method: entry ? 'PATCH' : 'POST', body: { symptom: symptom.trim(), severity, notes: notes.trim() || null, recorded_at: at.toISOString() } }),
      entry ? 'Entry updated' : 'Logged',
    )
  }
</script>

<Sheet bind:open title={entry ? 'Edit entry' : 'Log a symptom'}>
  <form class="stack" onsubmit={(e) => { e.preventDefault(); save() }}>
    <div class="field">
      <label for="symptom">Symptom</label>
      <input id="symptom" class="input" maxlength="120" required pattern=".*\S.*" placeholder="For example: headache" bind:value={symptom} />
      {#if !entry && suggestions.length}<div class="row">{#each suggestions as s}<button type="button" class="opt" aria-pressed={symptom === s} onclick={() => (symptom = s)}>{s}</button>{/each}</div>{/if}
    </div>
    <div class="field">
      <label for="severity">How bad is it?</label>
      <div class="slide">
        <input id="severity" type="range" min="1" max="10" bind:value={severity} aria-valuetext="{severity} out of 10" />
        <output class="num {band(severity)}" for="severity">{severity}</output>
      </div>
      <div class="ends small dim"><span>1, barely there</span><span>10, worst ever</span></div>
    </div>
    <div class="field"><label for="when">When</label><input id="when" class="input" type="datetime-local" bind:value={when} /></div>
    <div class="field"><label for="notes">Notes (optional)</label><textarea id="notes" class="input" maxlength="2000" placeholder="What helped, what made it worse, medicines you took" bind:value={notes}></textarea></div>
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    <div class="row">
      <button class="btn gold" disabled={busy}>{entry ? 'Save changes' : 'Save entry'}</button>
      {#if entry}
        <button type="button" class="btn bad" disabled={busy} onclick={() => (sure ? run(() => api('/api/journal/' + entry.id, { method: 'DELETE' }), 'Entry deleted') : (sure = true))}>{sure ? 'Yes, delete it for good' : 'Delete'}</button>
      {/if}
    </div>
  </form>
</Sheet>

<style>
  .slide { display: flex; align-items: center; gap: 1rem; }
  input[type='range'] { flex: 1; height: 2.75rem; margin: 0; cursor: pointer; }
  output { width: 2.9rem; padding: 0.35rem 0; border-radius: var(--r); text-align: center; font-size: 1.3rem; font-weight: 750; color: #0f172a; }
  .low { background: var(--self_care); }
  .mid { background: var(--gp); }
  .high { background: var(--emergency); color: #fff; }
  .ends { display: flex; justify-content: space-between; padding-right: 3.9rem; }
</style>
