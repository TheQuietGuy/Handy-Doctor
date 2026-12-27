<script lang="ts">
  import { api, loadUser, setToken } from '../lib/api.ts'
  import { app, go, toast } from '../lib/app.svelte.ts'
  import Password from '../lib/Password.svelte'
  import { pwOk } from '../lib/text.ts'

  let name = $state('')
  let email = $state('')
  let password = $state('')
  let repeat = $state('')
  let agreed = $state(false)
  let busy = $state(false)
  let error = $state('')
  let done = $state('') // the page whose form was sent

  // These pages share one component, so clear the last page's messages.
  $effect(() => {
    error = app.params.get('error') === 'google' ? "Google sign-in didn't finish. Try again, or use your email." : ''
    password = repeat = ''
    if (app.route !== done) done = ''
  })

  async function submit(fn: () => Promise<unknown>) {
    busy = true
    error = ''
    const page = app.route
    try {
      await fn()
      done = page
    } catch (e) {
      error = (e as Error).message
    }
    busy = false
  }

  const login = () =>
    submit(async () => {
      const d = await api<{ access_token: string }>('/api/accounts/login', { method: 'POST', body: { email, password, device_hint: navigator.userAgent.slice(0, 200) } })
      setToken(d.access_token)
      await loadUser()
    })
  const register = () =>
    submit(async () => {
      if (!pwOk(password)) throw new Error('Your password is missing something from the list below it.')
      if (!agreed) throw new Error('Please tick the box to continue.')
      await api('/api/accounts/register', { method: 'POST', body: { full_name: name.trim(), email, password } })
    })
  const forgot = () => submit(() => api('/api/accounts/forgot-password', { method: 'POST', body: { email } }))
  const reset = () =>
    submit(async () => {
      if (!pwOk(password)) throw new Error('Your password is missing something from the list below it.')
      if (password !== repeat) throw new Error("The passwords don't match.")
      await api('/api/accounts/reset-password', { method: 'POST', body: { token: app.params.get('token') ?? '', new_password: password, confirm_password: repeat } })
    })

  // Links in emails do their job as soon as they open.
  let used = ''
  $effect(() => {
    const token = app.params.get('token') ?? ''
    const verify = app.route === 'verify'
    if (used === token || !(verify || (app.route === 'change-email' && app.user))) return
    used = token
    submit(async () => {
      if (verify) {
        const d = await api<{ access_token: string }>('/api/accounts/verify-email', { method: 'POST', body: { token } })
        setToken(d.access_token)
      } else await api('/api/accounts/me/confirm-email-change', { method: 'POST', body: { token } })
      await loadUser()
      toast(verify ? 'Email verified' : 'Email changed')
      go(verify ? 'chat' : 'profile')
    })
  })
</script>

{#snippet google()}
  <div class="or"><span>or</span></div>
  <a class="btn line" href="/api/accounts/oauth/google/initiate">Continue with Google</a>
{/snippet}
{#snippet problem()}{#if error}<p class="error" role="alert">{error}</p>{/if}{/snippet}

<div class="page" style="--w: 27rem">
  {#if done === 'register'}
    <h1>Check your inbox</h1>
    <p>We sent a link to <strong>{email}</strong>. Open it to verify your email. It works for 24 hours.</p>
    <a class="btn gold" href="#/login">Go to sign in</a>
  {:else if done === 'forgot'}
    <h1>Check your inbox</h1>
    <p>If there's an account for that email, a reset link is on its way. It works for 15 minutes.</p>
    <a class="btn" href="#/login">Back to sign in</a>
  {:else if done === 'reset'}
    <h1>Password saved</h1>
    <p>You can sign in with your new password now.</p>
    <a class="btn gold" href="#/login">Sign in</a>
  {:else if app.route === 'login'}
    <h1>Sign in</h1>
    {#if app.next === 'chat'}<p class="dim">Your answers and past checks are saved to your account, so we need to know it's you.</p>{/if}
    <form class="stack" onsubmit={(e) => { e.preventDefault(); login() }}>
      {@render problem()}
      <div class="field"><label for="email">Email</label><input id="email" class="input" type="email" autocomplete="email" required bind:value={email} /></div>
      <Password label="Password" bind:value={password} />
      <button class="btn gold" disabled={busy}>Sign in</button>
      <a class="small" href="#/forgot">Forgot your password?</a>
    </form>
    {@render google()}
    <p>New here? <a href="#/register">Create an account</a></p>
  {:else if app.route === 'register'}
    <h1>Create your account</h1>
    <p class="dim">It's free. You can download or delete your data at any time.</p>
    <form class="stack" onsubmit={(e) => { e.preventDefault(); register() }}>
      {@render problem()}
      <div class="field"><label for="name">Full name</label><input id="name" class="input" autocomplete="name" minlength="2" maxlength="200" required bind:value={name} /></div>
      <div class="field"><label for="email">Email</label><input id="email" class="input" type="email" autocomplete="email" required bind:value={email} /></div>
      <Password label="Password" isNew bind:value={password} />
      <label class="agree"><input type="checkbox" bind:checked={agreed} />I understand that HandyDoctor gives general information, not a diagnosis.</label>
      <button class="btn gold" disabled={busy}>Create account</button>
    </form>
    {@render google()}
    <p>Already have an account? <a href="#/login">Sign in</a></p>
  {:else if app.route === 'forgot'}
    <h1>Reset your password</h1>
    <form class="stack" onsubmit={(e) => { e.preventDefault(); forgot() }}>
      {@render problem()}
      <div class="field"><label for="email">Your email</label><input id="email" class="input" type="email" autocomplete="email" required bind:value={email} /></div>
      <button class="btn gold" disabled={busy}>Send me a link</button>
    </form>
    <a href="#/login">Back to sign in</a>
  {:else if app.route === 'reset'}
    <h1>Choose a new password</h1>
    <p class="dim">This signs you out on your other devices.</p>
    <form class="stack" onsubmit={(e) => { e.preventDefault(); reset() }}>
      {@render problem()}
      <Password label="New password" isNew bind:value={password} />
      <Password label="New password again" bind:value={repeat} />
      <button class="btn gold" disabled={busy}>Save password</button>
    </form>
  {:else if error}
    <h1>This link didn't work</h1>
    <p>{error}</p>
    <p class="dim">Links stop working once used or after a while. {app.route === 'verify' ? 'Sign in and we can send you a new one.' : 'You can ask for a new one from your profile.'}</p>
    <a class="btn gold" href={app.user ? '#/profile' : '#/login'}>{app.user ? 'Go to your profile' : 'Sign in'}</a>
  {:else}
    <div class="empty"><div class="spin"></div><p>Checking your link</p></div>
  {/if}
</div>

<style>
  form { gap: 1.1rem; }
  .agree { display: flex; gap: 0.7rem; align-items: start; }
  .agree input { width: 1.4rem; height: 1.4rem; margin: 0.05rem 0 0; flex: none; }
  .or { display: flex; align-items: center; gap: 0.8rem; color: var(--ink-2); margin: -0.5rem 0; }
  .or::before, .or::after { content: ''; flex: 1; border-top: 1px solid var(--line); }
</style>
