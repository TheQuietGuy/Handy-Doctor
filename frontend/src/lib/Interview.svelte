<script lang="ts">
  // One question per screen, the way NHS 111 online does it.
  import { api } from './api.ts'
  import { app, check, toast, type Context } from './app.svelte.ts'
  import Icon from './Icon.svelte'
  import { DURATIONS, SEVERITIES } from './levels.ts'
  import { ageFrom } from './text.ts'

  let { done }: { done: (context: Context | null) => void } = $props()
  const iv = $derived(check.interview!)
  const me = $derived(iv.who === 'me')
  let heading: HTMLElement | undefined = $state()
  let loading = $state(false)

  const steps = ['who', 'age', 'duration', 'severity', 'signs', 'background'] as const
  const step = $derived(steps[iv.step])

  $effect(() => {
    void iv.step
    heading?.focus({ preventScroll: true })
    heading?.scrollIntoView({ block: 'nearest' })
  })

  const context = (): Context => ({
    who: iv.who,
    ...(iv.age != null && { age_years: iv.age }),
    ...(iv.duration && { duration: iv.duration }),
    ...(iv.severity && { severity: iv.severity }),
    ...(iv.background.trim() && { background: iv.background.trim() }),
    red_flags: Object.fromEntries(Object.entries(iv.answers).filter(([, a]) => a !== 'unsure').map(([id, a]) => [id, a === 'yes'])),
    unsure: iv.questions.filter((q) => (iv.answers[q.id] ?? 'unsure') === 'unsure').map((q) => q.id),
  })

  async function next() {
    if (step === 'age') {
      loading = true
      try {
        const plan = await api<{ emergency: boolean; questions: typeof iv.questions }>('/api/chat/interview', {
          method: 'POST', body: { complaint: iv.text, who: iv.who, age_years: iv.age },
        })
        iv.questions = plan.questions
        iv.answers = {}
        if (plan.emergency) return done(context()) // signs of an emergency already: answer now
      } catch (e) {
        return toast((e as Error).message, true)
      } finally {
        loading = false
      }
    }
    if (iv.step === steps.length - 1) done(context())
    else iv.step++
  }

  function back() {
    if (iv.step) iv.step--
    else {
      check.draft = iv.text
      check.interview = null
    }
  }
  function pickWho(who: Context['who']) {
    if (who !== iv.who || iv.age == null) iv.age = who === 'me' ? ageFrom(app.user?.date_of_birth) : null
    iv.who = who
    next()
  }
</script>

<section class="iv">
  <div class="row">
    <button class="btn sm back" onclick={back}><Icon name="back" size={18} />Back</button>
    <span class="grow"></span>
    <button class="btn sm back" onclick={() => done(null)}>Skip the questions</button>
  </div>
  <p class="dim">You said: “{iv.text}”</p>

  {#key step}
    <div class="q">
      <h1 bind:this={heading} tabindex="-1">
        {#if step === 'who'}Who is this for?
        {:else if step === 'age'}How old {me ? 'are you' : 'are they'}?
        {:else if step === 'duration'}How long has it been going on?
        {:else if step === 'severity'}How bad is it right now?
        {:else if step === 'signs'}{me ? 'Do you' : 'Do they'} have any of these?
        {:else}Any medicines, allergies or health conditions?{/if}
      </h1>

      {#if step === 'who'}
        <div class="opts">
          {#each [['me', 'Me'], ['child', 'My child'], ['other', 'Someone else']] as const as [v, text]}<button class="opt" onclick={() => pickWho(v)}>{text}</button>{/each}
        </div>
      {:else if step === 'age'}
        <form class="stack" onsubmit={(e) => { e.preventDefault(); next() }}>
          {#if !me}
            <p class="dim">Babies need different advice, so choose the right one if they're under 1.</p>
            <div class="opts across">
              {#each [[0.1, 'Under 3 months'], [0.4, '3 to 6 months'], [0.75, '6 to 12 months']] as const as [v, text]}<button type="button" class="opt" aria-pressed={iv.age === v} onclick={() => { iv.age = v; next() }}>{text}</button>{/each}
            </div>
          {/if}
          <div class="field">
            <label for="age">Age in years</label>
            <input id="age" class="input" type="number" inputmode="numeric" min="1" max="120" bind:value={() => (iv.age != null && iv.age >= 1 ? iv.age : null), (v) => (iv.age = v)} />
          </div>
          <div class="row"><button class="btn gold" disabled={loading}>{iv.age == null ? 'Continue without an age' : 'Continue'}</button></div>
        </form>
      {:else if step === 'duration' || step === 'severity'}
        <div class="opts">
          {#each Object.entries(step === 'duration' ? DURATIONS : SEVERITIES) as [v, text]}<button class="opt" aria-pressed={iv[step] === v} onclick={() => { iv[step as 'duration' | 'severity'] = v; next() }}>{text}</button>{/each}
        </div>
      {:else if step === 'signs'}
        <p class="dim">If you're not sure, say so. We'll be more careful. Anything you leave blank counts as not sure.</p>
        <div class="signs">
          {#each iv.questions as q}
            <div role="group" aria-labelledby={'q-' + q.id}>
              <p id={'q-' + q.id}>{q.text}</p>
              <div class="row">
                {#each [['yes', 'Yes'], ['no', 'No'], ['unsure', 'Not sure']] as const as [v, text]}<button class="opt" aria-pressed={iv.answers[q.id] === v} onclick={() => (iv.answers[q.id] = v)}>{text}</button>{/each}
              </div>
            </div>
          {/each}
        </div>
        <div class="row"><button class="btn gold" onclick={next}>Continue</button></div>
      {:else}
        <form class="stack" onsubmit={(e) => { e.preventDefault(); next() }}>
          <div class="field">
            <label for="background">This is optional. It can change the advice and helps your GP.</label>
            <textarea id="background" class="input" maxlength="500" placeholder="For example: asthma, allergic to penicillin, taking blood pressure tablets" bind:value={iv.background}></textarea>
          </div>
          <div class="row"><button class="btn gold">Get my advice</button></div>
        </form>
      {/if}
    </div>
  {/key}
  <p class="dim small num">Question {iv.step + 1} of {steps.length}</p>
</section>

<style>
  .iv { display: grid; gap: 1.25rem; }
  .back { background: none; margin-inline: -0.85rem; }
  .q { display: grid; gap: 1.1rem; animation: rise 0.28s cubic-bezier(0.2, 0.9, 0.3, 1); }
  h1 { outline: none; }
  .opts { display: grid; gap: 0.6rem; max-width: 26rem; }
  .opts .opt { min-height: 3.4rem; font-size: 1.05rem; }
  .across { grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); max-width: none; }
  #age { max-width: 9rem; }
  .signs { display: grid; }
  .signs > div { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0.6rem 1.5rem; padding: 0.9rem 0; border-top: 1px solid var(--line); }
  .signs p { flex: 1 1 17rem; font-weight: 600; }
</style>
