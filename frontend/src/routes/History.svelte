<script lang="ts">
  import Answer from '../lib/Answer.svelte'
  import { api, attempt, openSession } from '../lib/api.ts'
  import { check, toast, type Session } from '../lib/app.svelte.ts'
  import Icon from '../lib/Icon.svelte'
  import Sheet from '../lib/Sheet.svelte'
  import { fmtDate } from '../lib/text.ts'

  let list = $state<Session[] | null>(null)
  let total = $state(0)
  let q = $state('')
  let open = $state<Session | null>(null)
  let asking = $state(false)
  let busy = $state(false)
  const shown = $derived(list?.filter((s) => s.title.toLowerCase().includes(q.trim().toLowerCase())) ?? [])

  const more = () =>
    attempt(async () => {
      const d = await api<{ sessions: Session[]; total: number }>(`/api/chat/sessions?limit=50&offset=${list?.length ?? 0}`)
      list = [...(list ?? []), ...d.sessions]
      total = d.total
    })
  more()

  const show = (id: string) => attempt(async () => { open = await api<Session>('/api/chat/sessions/' + id) })
  const download = () =>
    attempt(async () => {
      const data = await api(`/api/chat/sessions/${open!.id}/export`)
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
      Object.assign(document.createElement('a'), { href: url, download: `handydoctor-check-${open!.created_at.slice(0, 10)}.json` }).click()
      setTimeout(() => URL.revokeObjectURL(url), 2000)
    })
  async function remove() {
    busy = true
    await attempt(async () => {
      const id = open!.id
      await api('/api/chat/sessions/' + id, { method: 'DELETE' })
      list = list!.filter((s) => s.id !== id)
      total--
      if (check.session?.id === id) check.session = null
      open = null
      asking = false
      toast('Check deleted')
    })
    busy = false
  }
</script>

<div class="page" style="--w: 46rem">
  {#if open}
    <button class="btn sm back" onclick={() => (open = null)}><Icon name="back" size={18} />All checks</button>
    <div>
      <h1>{open.title}</h1>
      <p class="dim">{fmtDate(open.created_at, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })}</p>
    </div>
    <div class="row">
      <button class="btn gold" onclick={() => attempt(() => openSession(open!.id))}>Continue this check</button>
      <button class="btn" onclick={download}><Icon name="download" size={18} />Download</button>
      <button class="btn bad" onclick={() => (asking = true)}><Icon name="trash" size={18} />Delete</button>
    </div>
    {#each open.messages as m, i (m.id)}
      {#if m.role === 'user'}<p class="said"><strong>You:</strong> {m.content}</p>{:else}<Answer bind:message={open.messages[i]} readOnly />{/if}
    {/each}
  {:else}
    <h1>Past checks</h1>
    {#if !list}
      <div class="empty"><div class="spin"></div></div>
    {:else if !total}
      <div class="empty"><h2>No checks yet</h2><p>When you finish a symptom check, it's saved here.</p><a class="btn gold" href="#/chat">Start a check</a></div>
    {:else}
      <div class="field"><label for="q">Search your checks</label><input id="q" class="input" type="search" bind:value={q} /></div>
      {#if shown.length}
        <div class="panel list">
          {#each shown as s (s.id)}
            <button onclick={() => show(s.id)}><span class="grow"><strong>{s.title}</strong><br /><span class="small dim">{fmtDate(s.updated_at)}</span></span><Icon name="chev" /></button>
          {/each}
        </div>
      {:else}<p class="dim">No checks match "{q}".</p>{/if}
      {#if list.length < total}<button class="btn" onclick={more}>Show older checks</button>{/if}
    {/if}
  {/if}
</div>
<Sheet bind:open={asking} title="Delete this check?">
  <p>It's removed for good. This can't be undone.</p>
  <div class="row"><button class="btn red" disabled={busy} onclick={remove}>Delete check</button><button class="btn" onclick={() => (asking = false)}>Keep it</button></div>
</Sheet>

<style>
  .back { justify-self: start; }
  .said { white-space: pre-wrap; }
  .empty .btn { margin-top: 1rem; }
</style>
