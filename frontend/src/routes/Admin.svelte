<script lang="ts">
  import { api, attempt } from '../lib/api.ts'
  import { app, toast } from '../lib/app.svelte.ts'
  import { fmtDate } from '../lib/text.ts'

  type Stats = {
    total_users: number; verified_users: number; users_pending_deletion: number; total_chat_sessions: number; messages_last_24h: number
    journal_entries_last_7d: number; severity_breakdown_last_7d: Record<string, number>; answer_feedback: Record<string, number>
  }
  type Row = { id: string; full_name: string; email: string; created_at: string; chat_session_count: number; is_email_verified: boolean; is_active: boolean; is_superuser: boolean }
  let stats = $state<Stats | null>(null)
  let users = $state<Row[]>([])
  let total = $state(0)
  let q = $state('')

  const load = () => attempt(async () => { stats = await api('/api/admin/stats') })
  load()
  $effect(() => {
    const search = q.trim()
    const t = setTimeout(
      () => attempt(async () => {
        const d = await api<{ users: Row[]; total: number }>('/api/admin/users?limit=50' + (search ? '&search=' + encodeURIComponent(search) : ''))
        if (search === q.trim()) [users, total] = [d.users, d.total] // ignore an answer to an older search
      }),
      search ? 250 : 0,
    )
    return () => clearTimeout(t)
  })

  async function setActive(u: Row, on: boolean) {
    u.is_active = on
    const ok = await attempt(async () => (await api(`/api/admin/users/${u.id}/active`, { method: 'PATCH', body: { is_active: on } }), true))
    if (ok) toast(on ? 'User activated' : 'User deactivated')
    else u.is_active = !on
  }
</script>

{#snippet bars(title: string, data: Record<string, number>, rows: [string, string, string][])}
  <div class="stack bars">
    <h2>{title}</h2>
    {#each rows as [key, name, color]}<div><span>{name}</span><span class="track"><i style="width: {((data[key] ?? 0) / Math.max(1, ...rows.map(([k]) => data[k] ?? 0))) * 100}%; background: {color}"></i></span><b class="num">{data[key] ?? 0}</b></div>{/each}
  </div>
{/snippet}

<div class="page" style="--w: 64rem">
  <div class="page-head"><h1>Admin</h1><button class="btn sm" onclick={load}>Refresh</button></div>
  {#if stats}
    <dl class="panel">
      {#each [['Users', stats.total_users], ['Verified', stats.verified_users], ['Symptom checks', stats.total_chat_sessions], ['Messages, 24 hours', stats.messages_last_24h], ['Journal entries, 7 days', stats.journal_entries_last_7d], ['Waiting to be deleted', stats.users_pending_deletion]] as [name, n]}<div><dt>{name}</dt><dd class="num">{n.toLocaleString('en-GB')}</dd></div>{/each}
    </dl>
    <div class="two">
      {@render bars('Advice given, last 7 days', stats.severity_breakdown_last_7d, [['green', 'Home or pharmacist', 'var(--self_care)'], ['amber', 'GP or today', 'var(--gp)'], ['red', 'Emergency', 'var(--emergency)']])}
      {@render bars('How people rated answers', stats.answer_feedback, [['up', 'Helpful', 'var(--self_care)'], ['down', 'Not helpful', 'var(--emergency)']])}
    </div>
  {/if}
  <div class="field search"><label for="q">Find a user</label><input id="q" class="input" type="search" bind:value={q} placeholder="Name or email" /></div>
  <div class="panel scroll">
    <table>
      <thead><tr><th>User</th><th>Joined</th><th>Checks</th><th>Verified</th><th>Active</th></tr></thead>
      <tbody>
        {#each users as u (u.id)}
          <tr>
            <td><strong>{u.full_name}</strong>{u.is_superuser ? ' (admin)' : ''}<br /><span class="small dim">{u.email}</span></td>
            <td>{fmtDate(u.created_at)}</td><td class="num">{u.chat_session_count}</td><td>{u.is_email_verified ? 'Yes' : 'No'}</td>
            <td><input type="checkbox" aria-label="{u.full_name} is active" checked={u.is_active} disabled={u.id === app.user?.id} onchange={(e) => setActive(u, e.currentTarget.checked)} /></td>
          </tr>
        {:else}<tr><td colspan="5" class="dim">No users match.</td></tr>{/each}
      </tbody>
    </table>
  </div>
  <p class="small dim">Showing {users.length} of {total}.</p>
</div>

<style>
  dl { display: grid; grid-template-columns: repeat(auto-fit, minmax(9.5rem, 1fr)); padding: 0.75rem; }
  dl div { display: flex; flex-direction: column-reverse; justify-content: flex-end; padding: 0.6rem 0.75rem; }
  dt { color: var(--ink-2); font-size: 0.9rem; }
  dd { font-size: 1.8rem; font-weight: 750; line-height: 1.1; }
  .two { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(20rem, 100%), 1fr)); gap: 2rem; }
  .bars { gap: 0.5rem; }
  .bars div { display: grid; grid-template-columns: 9.5rem 1fr 2.5rem; align-items: center; gap: 0.75rem; }
  .bars b { text-align: right; }
  .track { height: 0.9rem; background: var(--tint); }
  .track i { display: block; height: 100%; }
  .search { max-width: 22rem; }
  .scroll { overflow-x: auto; }
  table { min-width: 38rem; }
  th, td { padding: 0.7rem 1rem; text-align: left; border-bottom: 1px solid var(--line); }
  tr:last-child td { border-bottom: 0; }
  th { font-size: 0.9rem; }
  input[type='checkbox'] { width: 1.5rem; height: 1.5rem; }
</style>
