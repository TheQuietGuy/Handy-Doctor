<script lang="ts">
  import { tick } from 'svelte'
  import Answer from '../lib/Answer.svelte'
  import { api, attempt, openSession } from '../lib/api.ts'
  import { app, check, go, toast, type Context, type Entry, type Message, type Session } from '../lib/app.svelte.ts'
  import GpSummary from '../lib/GpSummary.svelte'
  import Icon from '../lib/Icon.svelte'
  import Interview from '../lib/Interview.svelte'
  import { reduced } from '../lib/spring.ts'
  import { ageFrom, ageText, soundsUrgent } from '../lib/text.ts'
  import Verify from '../lib/Verify.svelte'

  const examples = ['Headache for three days', 'My child has a temperature of 38.5°C', 'Sore throat and swollen glands', 'Pain when I pee', 'An itchy rash on my arm']
  const verified = $derived(!!app.user?.is_email_verified)
  let sending = $state(false)
  let failed = $state<{ text: string; context: Context | null; error: string } | null>(null)
  let journal = $state<Entry[] | null>(null)
  let how = $state<'better' | 'same' | 'worse' | null>(null)
  let end: HTMLElement | undefined = $state()

  // A reminder email links here with the check to follow up.
  $effect(() => {
    const id = app.route === 'checkin' && app.params.get('session')
    if (id) attempt(() => openSession(id)).then((ok) => ok === undefined && !check.session && go('chat'))
  })
  $effect(() => {
    if (check.start && verified) {
      check.start = false
      send()
    }
  })

  const showEnd = async () => {
    await tick()
    end?.scrollIntoView({ block: 'start', behavior: reduced() ? 'auto' : 'smooth' })
  }

  async function send() {
    const text = check.draft.trim()
    if (!text || sending) return
    if (check.session) return deliver(text, null)
    // Emergency signs in the first message get an answer at once, with no questions.
    sending = true
    const age = ageFrom(app.user?.date_of_birth)
    const plan = await attempt(() => api<{ emergency: boolean }>('/api/chat/interview', { method: 'POST', body: { complaint: text, who: 'me' } }))
    sending = false
    if (!plan) {
      if (soundsUrgent(text)) app.sos = true // can't reach the server: at least show the numbers
      return
    }
    if (plan.emergency) return deliver(text, null)
    check.interview = { text, step: 0, who: 'me', age, questions: [], answers: {}, background: '' }
    check.draft = ''
  }

  /** Send to the server. If it fails, the text and the interview answers are kept for "Try again". */
  async function deliver(text: string, context: Context | null) {
    failed = null
    check.interview = null
    check.draft = ''
    check.askHow = false
    sending = true
    showEnd()
    try {
      check.session ??= { ...(await api<Session>('/api/chat/sessions', { method: 'POST' })), title: text, messages: [] }
      const d = await api<{ user_message: Message; assistant_message: Message }>(`/api/chat/sessions/${check.session.id}/messages`, {
        method: 'POST', body: { content: text, ...(context && { context }) },
      })
      add(d)
    } catch (e) {
      failed = { text, context, error: (e as Error).message }
      if (soundsUrgent(text)) app.sos = true
    }
    sending = false
  }

  function add(d: { user_message: Message; assistant_message: Message }) {
    check.session!.messages.push(d.user_message, d.assistant_message)
    showEnd()
  }

  async function checkin(severity?: number) {
    const status = how
    await attempt(async () => {
      add(await api(`/api/chat/sessions/${check.session!.id}/checkin`, { method: 'POST', body: { status, ...(severity && { severity }) } }))
      check.askHow = false
      how = null
      if (severity) toast('Added to your journal')
    })
  }

  function reset() {
    Object.assign(check, { session: null, interview: null, askHow: false, draft: '' })
    failed = null
  }

  async function print() {
    journal = (await api<{ entries: Entry[] }>('/api/journal?days=14').catch(() => ({ entries: [] }))).entries
    await tick()
    window.print()
  }

  const Speech = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition
  let rec = $state.raw<any>(null)
  function listen() {
    if (rec) return rec.stop()
    const before = check.draft ? check.draft.trimEnd() + ' ' : ''
    rec = new Speech()
    rec.lang = 'en-GB'
    rec.interimResults = true
    rec.onresult = (e: any) => (check.draft = before + [...e.results].map((r: any) => r[0].transcript).join(''))
    rec.onerror = (e: any) => e.error === 'not-allowed' && toast('Allow the microphone to speak your symptoms.', true)
    rec.onend = () => (rec = null)
    rec.start()
  }
</script>

{#snippet composer(label: string, placeholder: string)}
  <form class="composer" onsubmit={(e) => { e.preventDefault(); send() }}>
    <label for="say" class={{ sr: !!check.session }}>{label}</label>
    <div class="box">
      <textarea
        id="say" rows={check.session ? 1 : 3} maxlength="4000" {placeholder} disabled={!verified} bind:value={check.draft}
        onkeydown={(e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); send() } }}
      ></textarea>
      {#if Speech}<button type="button" class={['icon-btn', { live: rec }]} disabled={!verified} aria-label={rec ? 'Stop listening' : 'Speak instead of typing'} onclick={listen}><Icon name={rec ? 'stop' : 'mic'} /></button>{/if}
      <button class="btn gold" disabled={!check.draft.trim() || sending}>{check.session ? 'Send' : 'Continue'}</button>
    </div>
  </form>
{/snippet}

<div class="page" style="--w: 46rem">
  {#if !verified}<Verify text="Verify your email to start a check." />{/if}

  {#if check.interview}
    <Interview done={(context) => deliver(check.interview!.text, context)} />
  {:else if !check.session && !sending && !failed}
    <div class="stack">
      <h1>What's bothering you?</h1>
      <p class="dim">Say what you feel, where it is and what makes it better or worse. For an emergency, don't type. Call 999.</p>
    </div>
    {@render composer('Your symptoms', 'For example: my throat has been sore for two days and it hurts to swallow')}
    <div>
      <p class="dim small" id="ex">Or start from an example</p>
      <ul class="examples" aria-labelledby="ex">
        {#each examples as text}<li><button class="opt" disabled={!verified} onclick={() => { check.draft = text; send() }}>{text}</button></li>{/each}
      </ul>
    </div>
  {:else}
    <div class="page-head">
      <h1>Your check</h1>
      <div class="row">
        <button class="btn sm" onclick={print} disabled={!check.session?.messages.length}><Icon name="print" size={18} />GP summary</button>
        <button class="btn sm" onclick={reset}><Icon name="plus" size={18} />New check</button>
      </div>
    </div>

    {#each check.session?.messages ?? [] as m, i (m.id)}
      {#if i === check.session!.messages.length - 2 || (i === 0 && check.session!.messages.length === 1)}<span bind:this={end} class="end"></span>{/if}
      {#if m.role === 'user'}
        <div class="said">
          <p>{m.content}</p>
          {#if m.context}<p class="small">{[{ me: '', child: 'For my child', other: 'For someone else' }[m.context.who], m.context.age_years != null && ageText(m.context.age_years).replace('aged', 'Aged'), m.answers.length && `${m.answers.length} warning signs checked`].filter(Boolean).join(', ')}</p>{/if}
        </div>
      {:else}
        <div class="in"><Answer bind:message={check.session!.messages[i]} /></div>
      {/if}
    {/each}

    <div aria-live="polite">
      {#if sending}<div class="wait"><div class="spin"></div><p>Checking your answers against the warning signs</p></div>{/if}
    </div>
    {#if failed}
      <div class="stack">
        <div class="said"><p>{failed.text}</p></div>
        <div class="note red" role="alert"><Icon name="alert" /><span class="grow">{failed.error} Your answers are saved here. If it's urgent, don't wait: call 111, or 999 in an emergency.</span><button class="btn sm" onclick={() => deliver(failed!.text, failed!.context)}>Try again</button></div>
      </div>
    {/if}

    {#if check.askHow && !sending}
      <section class="panel pad stack">
        {#if !how}
          <h2>How are you now?</h2>
          <div class="row">
            {#each [['better', 'Better'], ['same', 'About the same'], ['worse', 'Worse']] as const as [v, text]}<button class="opt" onclick={() => (how = v)}>{text}</button>{/each}
            <span class="grow"></span><button class="btn sm" onclick={() => (check.askHow = false)}>Not now</button>
          </div>
        {:else}
          <h2>How bad is it, from 1 to 10?</h2>
          <p class="dim">1 is barely there, 10 is the worst ever. This goes in your journal.</p>
          <div class="row">
            {#each { length: 10 } as _, n}<button class="opt score num" onclick={() => checkin(n + 1)}>{n + 1}</button>{/each}
            <button class="btn" onclick={() => checkin()}>Skip</button>
          </div>
        {/if}
      </section>
    {/if}
    {#if check.session && !sending && !failed}{@render composer('Add more or ask a question', 'Add more')}{/if}
  {/if}
  <p class="dim small">General information, not a diagnosis.</p>
</div>
{#if journal && check.session}<GpSummary session={check.session} {journal} />{/if}

<style>
  .composer { display: grid; gap: 0.4rem; }
  .composer label { font-weight: 650; }
  .box { display: flex; align-items: end; gap: 0.35rem; padding: 0.45rem; border: 2px solid var(--field); border-radius: 1rem; background: var(--surface); }
  .box:focus-within { border-color: var(--gold-ink); }
  textarea { flex: 1; min-width: 0; padding: 0.5rem 0.6rem; border: 0; outline: none; background: none; resize: none; field-sizing: content; max-height: 14rem; font-size: 1.05rem; caret-color: var(--gold-ink); }
  textarea::placeholder { color: var(--ink-2); opacity: 1; }
  .live { background: var(--emergency); color: #fff; }
  .examples { list-style: none; padding: 0; margin-top: 0.6rem; display: flex; flex-wrap: wrap; gap: 0.5rem; }
  .examples .opt { font-weight: 500; }
  .said { justify-self: end; max-width: 85%; padding: 0.7rem 1.1rem; border-radius: 1rem 1rem 0.25rem; background: var(--tint); }
  .said p:first-child { white-space: pre-wrap; }
  .said .small { color: var(--ink-2); }
  .in { animation: rise 0.35s cubic-bezier(0.2, 0.9, 0.3, 1); }
  .end { height: 0; margin-bottom: -1.5rem; scroll-margin-top: 1rem; }
  .wait { display: flex; align-items: center; gap: 0.8rem; color: var(--ink-2); }
  .wait .spin { margin: 0; }
  .score { min-width: 2.9rem; text-align: center; padding-inline: 0.4rem; }
</style>
