<script lang="ts">
  import { api, attempt, signedOut } from '../lib/api.ts'
  import { app, check, go, toast, type User } from '../lib/app.svelte.ts'
  import Icon from '../lib/Icon.svelte'
  import Password from '../lib/Password.svelte'
  import Segments from '../lib/Segments.svelte'
  import Sheet from '../lib/Sheet.svelte'
  import { fmtDate, pwOk } from '../lib/text.ts'
  import Verify from '../lib/Verify.svelte'

  const user = $derived(app.user!)
  const local = $derived(user.auth_provider === 'local')
  let form = $state({ full_name: app.user!.full_name, date_of_birth: app.user!.date_of_birth ?? '', gender: app.user!.gender ?? '', country: app.user!.country ?? '' })
  let busy = $state(false)
  let error = $state('')
  let sheet = $state<'password' | 'email' | 'delete' | null>(null)
  let current = $state('')
  let next = $state('')
  let repeat = $state('')
  let newEmail = $state('')

  const PREFS = [
    ['session_summaries', 'Check summaries', 'A copy of the advice after each check'],
    ['followup_reminders', 'Follow-up reminders', 'An email a couple of days later to ask how you are'],
    ['product_updates', 'Product updates', 'News about new features'],
    ['security_alerts', 'Security alerts', 'New sign-ins and account changes'],
  ] as const
  let prefs = $state<Record<string, boolean>>({})
  let devices = $state<{ id: string; device_hint: string | null; created_at: string }[]>([])
  let deletion = $state<{ execute_after: string; cancelled_at: string | null } | null>(null)

  const loadDevices = async () => (devices = await api('/api/accounts/me/sessions'))
  // 404 means no deletion is planned
  const loadDeletion = async () => (deletion = await api<NonNullable<typeof deletion>>('/api/accounts/me/deletion-status').catch(() => null))
  attempt(async () => { prefs = await api('/api/accounts/me/notification-prefs') })
  attempt(loadDevices)
  loadDeletion()

  const saved = () => { try { return localStorage.getItem('hd-theme') ?? 'system' } catch { return 'system' } }
  let theme = $state(saved())
  function setTheme(t: string) {
    if (t === 'system') delete document.documentElement.dataset.theme
    else document.documentElement.dataset.theme = t
    try { t === 'system' ? localStorage.removeItem('hd-theme') : localStorage.setItem('hd-theme', t) } catch { /* storage is blocked: the theme lasts until the page closes */ }
  }

  async function save() {
    busy = true
    await attempt(async () => {
      app.user = await api<User>('/api/accounts/me', {
        method: 'PATCH', body: { full_name: form.full_name.trim(), date_of_birth: form.date_of_birth || null, gender: form.gender || null, country: form.country.trim() || null },
      })
      toast('Changes saved')
    })
    busy = false
  }
  async function setPref(name: string, on: boolean) {
    prefs[name] = on
    if (!(await attempt(async () => (await api('/api/accounts/me/notification-prefs', { method: 'PATCH', body: { [name]: on } }), true)))) prefs[name] = !on
  }
  function device(ua: string | null) {
    const find = (list: [RegExp, string][]) => list.find(([re]) => re.test(ua ?? ''))?.[1]
    const browser = find([[/Edg\//, 'Edge'], [/Firefox\//, 'Firefox'], [/Chrome\//, 'Chrome'], [/Safari\//, 'Safari']])
    const os = find([[/iPhone|iPad/, 'iOS'], [/Android/, 'Android'], [/Mac OS X/, 'macOS'], [/Windows/, 'Windows'], [/Linux/, 'Linux']])
    return [browser ?? 'Unknown browser', os].filter(Boolean).join(' on ')
  }

  function openSheet(name: typeof sheet) {
    current = next = repeat = newEmail = error = ''
    sheet = name
  }
  async function submit(path: string, body: unknown, message: string, after?: () => unknown) {
    busy = true
    error = ''
    try {
      await api('/api/accounts/me/' + path, { method: 'POST', body })
      sheet = null
      toast(message)
      await after?.()
    } catch (e) {
      error = (e as Error).message
    }
    busy = false
  }
  function changePassword() {
    if (!pwOk(next)) return (error = 'Your new password is missing something from the list.')
    if (next !== repeat) return (error = "The new passwords don't match.")
    submit('change-password', { current_password: current, new_password: next, confirm_password: repeat }, 'Password changed', loadDevices)
  }
  const logout = () =>
    attempt(async () => {
      await api('/api/accounts/logout', { method: 'POST' })
      signedOut()
      Object.assign(check, { draft: '', session: null, interview: null, askHow: false }) // shared computer: leave nothing behind
      app.next = null
      go('home')
    })
</script>

<div class="page" style="--w: 42rem">
  <div><h1>{user.full_name}</h1><p class="dim">{user.email}</p></div>
  {#if deletion && !deletion.cancelled_at}
    <div class="note red"><span class="grow"><strong>Your account will be deleted on {fmtDate(deletion.execute_after, { day: 'numeric', month: 'long' })}.</strong></span>
      <button class="btn sm" onclick={() => attempt(async () => { await api('/api/accounts/me/cancel-deletion', { method: 'DELETE' }); await loadDeletion(); toast('Deletion cancelled') })}>Keep my account</button></div>
  {/if}
  {#if !user.is_email_verified}<Verify text="Your email isn't verified yet." />{/if}

  <section>
    <h2>About you</h2>
    <p class="dim small">Your date of birth fills in your age in a check. Your GP summary uses it too.</p>
    <form class="stack" onsubmit={(e) => { e.preventDefault(); save() }}>
      <div class="field"><label for="name">Full name</label><input id="name" class="input" minlength="2" maxlength="200" required autocomplete="name" bind:value={form.full_name} /></div>
      <div class="two">
        <div class="field"><label for="dob">Date of birth</label><input id="dob" class="input" type="date" autocomplete="bday" max={new Date().toLocaleDateString('sv')} bind:value={form.date_of_birth} /></div>
        <div class="field"><label for="gender">Gender</label>
          <select id="gender" class="input" bind:value={form.gender}><option value="">Not set</option><option value="female">Female</option><option value="male">Male</option><option value="non_binary">Non-binary</option><option value="prefer_not_to_say">Prefer not to say</option></select></div>
      </div>
      <div class="field"><label for="country">Country</label><input id="country" class="input" maxlength="100" autocomplete="country-name" bind:value={form.country} /></div>
      <div><button class="btn gold" disabled={busy}>Save changes</button></div>
    </form>
  </section>

  <section>
    <h2>Appearance</h2>
    <Segments label="Theme" bind:value={theme} onpick={setTheme} options={[['system', 'Match my device'], ['light', 'Light'], ['dark', 'Dark']]} />
  </section>

  <section>
    <h2>Emails</h2>
    <div class="panel list">
      {#each PREFS as [id, title, sub]}
        <label><span class="grow"><strong>{title}</strong><br /><span class="small dim">{sub}</span></span><input type="checkbox" checked={!!prefs[id]} onchange={(e) => setPref(id, e.currentTarget.checked)} /></label>
      {/each}
    </div>
  </section>

  <section>
    <h2>Sign-in</h2>
    <div class="panel list">
      {#if local}
        <button onclick={() => openSheet('password')}><strong class="grow">Change password</strong><Icon name="chev" /></button>
        <button onclick={() => openSheet('email')}><strong class="grow">Change email</strong><Icon name="chev" /></button>
      {:else}<p>You sign in with Google.</p>{/if}
      {#each devices as d (d.id)}
        <div><span class="grow"><strong>{device(d.device_hint)}</strong><br /><span class="small dim">Signed in {fmtDate(d.created_at)}</span></span>
          <button class="btn sm" onclick={() => attempt(async () => { await api('/api/accounts/me/sessions/' + d.id, { method: 'DELETE' }); await loadDevices(); toast('Device signed out') })}>Sign out</button></div>
      {/each}
    </div>
  </section>

  <section>
    <h2>Your data</h2>
    <div class="panel list">
      <button onclick={() => submit('export', undefined, `We're emailing your data to ${user.email}`).then(() => error && toast(error, true))} disabled={busy}><span class="grow"><strong>Email me my data</strong><br /><span class="small dim">Everything we hold about you, in one file</span></span><Icon name="download" /></button>
      <button class="danger" onclick={() => openSheet('delete')}><span class="grow"><strong>Delete my account</strong><br /><span class="small dim">You have 14 days to change your mind</span></span><Icon name="chev" /></button>
    </div>
  </section>
  <button class="btn" onclick={logout}>Sign out</button>
</div>

<Sheet bind:open={() => sheet === 'password', (v) => { if (!v) sheet = null }} title="Change password">
  <form class="stack" onsubmit={(e) => { e.preventDefault(); changePassword() }}>
    <Password label="Current password" bind:value={current} />
    <Password label="New password" isNew bind:value={next} />
    <Password label="New password again" bind:value={repeat} />
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    <div><button class="btn gold" disabled={busy}>Change password</button></div>
  </form>
</Sheet>
<Sheet bind:open={() => sheet === 'email', (v) => { if (!v) sheet = null }} title="Change email">
  <form class="stack" onsubmit={(e) => { e.preventDefault(); submit('change-email', { new_email: newEmail, current_password: current }, 'We sent a link to your new address') }}>
    <p>We'll send a link to the new address. Nothing changes until you open it.</p>
    <div class="field"><label for="new-email">New email</label><input id="new-email" class="input" type="email" autocomplete="email" required bind:value={newEmail} /></div>
    <Password label="Current password" bind:value={current} />
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    <div><button class="btn gold" disabled={busy}>Send the link</button></div>
  </form>
</Sheet>
<Sheet bind:open={() => sheet === 'delete', (v) => { if (!v) sheet = null }} title="Delete your account?">
  <form class="stack" onsubmit={(e) => { e.preventDefault(); submit('request-deletion', local ? { current_password: current } : {}, 'Your account will be deleted in 14 days', loadDeletion) }}>
    <p>Your account, checks and journal are deleted for good after 14 days. Until then you can sign in and cancel.</p>
    {#if local}<Password label="Your password" bind:value={current} />{/if}
    {#if error}<p class="error" role="alert">{error}</p>{/if}
    <div class="row"><button class="btn red" disabled={busy}>Delete in 14 days</button><button type="button" class="btn" onclick={() => (sheet = null)}>Keep my account</button></div>
  </form>
</Sheet>

<style>
  section { display: grid; gap: 0.7rem; justify-items: stretch; padding-top: 0.75rem; }
  section > :global(.seg) { justify-self: start; }
  .two { display: grid; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); gap: 1rem; }
  input[type='checkbox'] { width: 1.5rem; height: 1.5rem; flex: none; }
  label { cursor: pointer; }
  .danger strong { color: var(--bad); }
</style>
