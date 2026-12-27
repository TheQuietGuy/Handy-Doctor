<script lang="ts">
  import type { Component } from 'svelte'
  import { loadUser, refresh } from './lib/api.ts'
  import { app, go } from './lib/app.svelte.ts'
  import Icon from './lib/Icon.svelte'
  import type { IconName } from './lib/icons.ts'
  import Sos from './lib/Sos.svelte'
  import logo from './logo.webp'
  import Home from './routes/Home.svelte'

  type Load = () => Promise<{ default: Component }>
  const auth: Load = () => import('./routes/Auth.svelte')
  const profile: Load = () => import('./routes/Profile.svelte')
  const chat: Load = () => import('./routes/Check.svelte')
  // [page, title, needs sign-in]. Each page is its own download, fetched on first visit.
  const routes: Record<string, [Load, string, boolean?]> = {
    login: [auth, 'Sign in'], register: [auth, 'Create an account'], forgot: [auth, 'Reset your password'],
    reset: [auth, 'Choose a new password'], verify: [auth, 'Verify your email'], 'change-email': [auth, 'Confirm your email', true],
    care: [() => import('./routes/Care.svelte'), 'Care nearby'],
    chat: [chat, 'Symptom check', true], checkin: [chat, 'How are you now?', true],
    journal: [() => import('./routes/Journal.svelte'), 'Symptom journal', true],
    history: [() => import('./routes/History.svelte'), 'Past checks', true],
    profile: [profile, 'Profile', true],
    admin: [() => import('./routes/Admin.svelte'), 'Admin', true],
  }
  const tabs: [string, string, IconName][] = [
    ['chat', 'Check', 'chat'], ['journal', 'Journal', 'journal'], ['care', 'Nearby', 'pin'], ['history', 'History', 'history'], ['profile', 'Profile', 'user'],
  ]

  refresh().then((ok) => (ok ? loadUser().catch(() => {}) : undefined)).then(() => (app.ready = true))

  const page = $derived(routes[app.route])
  const load = $derived(page?.[0]) // on its own, so two routes that share a page don't mount it twice
  const locked = $derived(!!page?.[2] && !app.user)
  const inApp = $derived(!!app.user && !!page && page[0] !== auth)
  const nav = $derived(app.isAdmin ? [...tabs, ['admin', 'Admin', 'admin'] as (typeof tabs)[0]] : tabs)
  let main: HTMLElement

  $effect(() => {
    if (!app.ready) return
    if (app.route === 'signed-in') go(app.user ? (app.next ?? 'chat') : 'login') // back from Google
    else if (app.route === 'oauth-error') go('login&error=google')
    else if (locked) {
      app.next = location.hash.slice(1).replace(/^\//, '')
      go('login')
    } else if (app.user && ['login', 'register'].includes(app.route)) {
      const next = app.next ?? 'chat'
      app.next = null
      go(next)
    }
  })

  let first = true
  $effect(() => {
    document.title = page ? `${page[1]} · HandyDoctor` : 'HandyDoctor: know how urgent it is'
    void app.route
    if (first) first = false
    else {
      scrollTo(0, 0)
      main.focus({ preventScroll: true }) // tells screen readers the page changed
    }
  })
</script>

<a class="skip btn gold" href="#main" onclick={(e) => { e.preventDefault(); main.focus() }}>Skip to content</a>

<div class={['shell', { 'in-app': inApp }]}>
  <header class="board">
    <a class="brand" href={app.user ? '#/chat' : '#/'}><img src={logo} alt="" width="52" height="44" />HandyDoctor</a>
    <nav aria-label="Main">
      {#if inApp}
        {#each nav as [name, text, icon]}
          <a href="#/{name}" aria-current={app.route === name ? 'page' : undefined}><Icon name={icon} size={22} /><span>{text}</span></a>
        {/each}
      {:else}
        <a href="#/care" aria-current={app.route === 'care' ? 'page' : undefined}>Care nearby</a>
        {#if app.user}<a href="#/chat">Open the app</a>{:else}<a href="#/login" aria-current={app.route === 'login' ? 'page' : undefined}>Sign in</a>{/if}
      {/if}
    </nav>
    <button class="btn red sos" onclick={() => (app.sos = true)}><Icon name="phone" size={18} />Get help now</button>
  </header>

  <main bind:this={main} tabindex="-1">
    {#if !app.online}
      <div class="note red offline" role="status"><Icon name="offline" /><span class="grow">You're offline. Phone calls still work.</span><button class="btn sm red" onclick={() => (app.sos = true)}>Emergency numbers</button></div>
    {/if}
    {#if !page}
      <Home />
    {:else if locked && app.ready}
      <!-- moving to sign-in -->
    {:else if !app.ready && page[2]}
      <div class="wait"><div class="spin"></div></div>
    {:else}
      {#await load!()}
        <div class="wait"><div class="spin"></div></div>
      {:then { default: Page }}
        <Page />
      {:catch}
        <div class="empty wait"><h2>This page couldn't load</h2><p>Check your connection.</p><button class="btn gold" onclick={() => location.reload()}>Try again</button></div>
      {/await}
    {/if}
  </main>
</div>

<div class="toast" role="status" aria-live="polite">
  {#if app.toast}
    {#key app.toast}<div class="board"><Icon name={app.toast.bad ? 'alert' : 'check'} />{app.toast.text}</div>{/key}
  {/if}
</div>
<Sos />

<style>
  .skip { position: fixed; z-index: 30; top: 0.5rem; left: 0.5rem; translate: 0 -5rem; }
  .skip:focus { translate: 0; }
  .shell { min-height: 100dvh; display: flex; flex-direction: column; }
  header { display: flex; align-items: center; gap: 0.5rem 1.25rem; padding: 0.7rem max(1.25rem, env(safe-area-inset-left)); }
  .brand { display: flex; align-items: center; gap: 0.5rem; font-size: 1.15rem; font-weight: 750; text-decoration: none; margin-right: auto; }
  nav { display: flex; gap: 0.25rem; }
  nav a { display: flex; align-items: center; gap: 0.7rem; min-height: 2.75rem; padding: 0.4rem 0.8rem; border-radius: var(--r); font-weight: 600; text-decoration: none; color: var(--on-navy-2); transition: transform 0.12s ease-out; }
  nav a:hover { color: var(--on-navy); }
  nav a:active { transform: scale(0.97); }
  nav a[aria-current] { color: var(--on-navy); background: var(--navy-2); }
  main { flex: 1; min-width: 0; outline: none; display: flex; flex-direction: column; }
  .offline { border-radius: 0; }
  .wait { padding: 5rem 1rem; }
  .toast { position: fixed; z-index: 20; inset: auto 1rem 5.5rem; display: grid; place-items: center; pointer-events: none; }
  .toast div { display: flex; align-items: center; gap: 0.6rem; max-width: 30rem; padding: 0.75rem 1.1rem; border-radius: var(--r); border: 1px solid #6d7fa6; box-shadow: var(--shadow); font-weight: 600; animation: rise 0.3s cubic-bezier(0.2, 0.9, 0.3, 1); }

  @media (max-width: 55.99rem) {
    header:has(.sos) { padding-block: 0.5rem; }
    .sos { min-height: 2.6rem; padding-inline: 0.8rem; white-space: nowrap; }
    .in-app nav {
      position: fixed; z-index: 10; inset: auto 0 0; justify-content: space-around; gap: 0;
      padding: 0.3rem 0.4rem max(0.3rem, env(safe-area-inset-bottom)); background: var(--navy);
    }
    .in-app nav a { flex: 1; flex-direction: column; justify-content: center; gap: 0.1rem; padding: 0.35rem 0.1rem; font-size: 0.8rem; }
    .in-app nav a[aria-current] { box-shadow: inset 0 3px var(--gold); border-radius: 0 0 var(--r) var(--r); }
    .in-app main { padding-bottom: calc(4rem + env(safe-area-inset-bottom)); }
    .in-app ~ .toast { bottom: 5.5rem; }
  }
  @media (max-width: 40rem) {
    .shell:not(.in-app) header { flex-wrap: wrap; column-gap: 0.4rem; padding-inline: 1rem; }
    .shell:not(.in-app) nav { order: 3; width: 100%; margin: -0.35rem 0 0 -0.8rem; }
  }
  @media (min-width: 56rem) {
    .in-app { flex-direction: row; }
    .in-app header { position: sticky; top: 0; height: 100dvh; width: var(--side); flex: none; flex-direction: column; align-items: stretch; padding: 1.25rem 0.9rem; gap: 1.5rem; }
    .in-app .brand { margin: 0 0.3rem; }
    .in-app nav { flex-direction: column; flex: 1; }
    .in-app nav a[aria-current] { box-shadow: inset 0 0 0 2px var(--gold); }
  }
</style>
