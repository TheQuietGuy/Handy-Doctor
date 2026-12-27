<script lang="ts">
  import { api, attempt } from './api.ts'
  import { check, go, toast, type Message } from './app.svelte.ts'
  import Icon from './Icon.svelte'
  import { LEVELS, ORDER, type Level } from './levels.ts'
  import Prose from './Prose.svelte'
  import Sign from './Sign.svelte'
  import { plain, splitAnswer } from './text.ts'

  let { message = $bindable(), readOnly = false }: { message: Message; readOnly?: boolean } = $props()

  const level = $derived<Level>(message.care_level ?? 'gp')
  const info = $derived(LEVELS[level])
  const parts = $derived(splitAnswer(message.content, info.label))
  const crisis = $derived(message.reasons.some((r) => r.id === 'crisis' || r.id === 'q:mood_safety'))
  const spoken = $derived(`${crisis ? '' : info.label + '. '}${plain(message.content.split('⚕️')[0])}`)
  let speaking = $state(false)

  $effect(() => () => { if (speaking) speechSynthesis.cancel() })

  function speak() {
    speechSynthesis.cancel()
    if (speaking) return (speaking = false)
    const u = new SpeechSynthesisUtterance(spoken)
    u.lang = 'en-GB'
    u.onend = u.onerror = () => (speaking = false)
    speaking = true
    speechSynthesis.speak(u)
  }
  const copy = () => navigator.clipboard.writeText(spoken).then(() => toast('Copied'), () => toast("Couldn't copy. Select the text instead.", true))

  async function rate(rating: 'up' | 'down') {
    const next = message.feedback === rating ? null : rating
    await attempt(async () => {
      await api(`/api/chat/messages/${message.id}/feedback`, { method: 'POST', body: { rating: next } })
      message.feedback = next
      if (next) toast('Thanks for the feedback')
    })
  }
</script>

<article class="answer">
  <div class="board top">
    {#if crisis}
      <h2>Please talk to someone now</h2>
    {:else}
      <h2 class="sr">Advice: {info.label}</h2>
      <Sign {level} big />
      <ol class="scale" aria-label="Urgency {info.rank + 1} of 5">
        {#each ORDER as l}<li class={{ here: l === level }} style="--c: var(--{l})"><i></i>{LEVELS[l].short}</li>{/each}
      </ol>
    {/if}
    {#if level === 'emergency'}
      <div class="row calls">
        <a class="btn red" href="tel:999"><Icon name="phone" />Call 999</a>
        {#if crisis}
          <a class="btn line" href="tel:116123">Samaritans 116 123</a><a class="btn line" href="tel:111">NHS 111</a>
        {:else}
          <button class="btn line" onclick={() => { check.careKind = 'ae'; go('care') }}>Nearest A&E</button>
        {/if}
      </div>
    {:else if level === 'urgent'}
      <div class="row calls"><a class="btn gold" href="tel:111"><Icon name="phone" />Call 111</a></div>
    {/if}
  </div>

  <div class="body">
    <Prose text={parts.advice} />
    {#if parts.net}<section class="net"><Prose text={parts.net} /></section>{/if}

    {#if message.reasons.length && !crisis}
      <details>
        <summary>Why this level?</summary>
        <ul>{#each message.reasons as r}<li>{r.reason} <span class="dim">({r.source})</span></li>{/each}</ul>
      </details>
    {/if}
    {#if message.citations.length}
      <p class="small dim">Based on {#each message.citations as c, i}{i ? ', ' : ''}{#if c.url}<a href={c.url} target="_blank" rel="noopener">{c.source}</a>{:else}{c.source}{/if}{/each}. Written by HandyDoctor, not the NHS.</p>
    {/if}

    <div class="row actions">
      {#if info.find && level !== 'emergency'}
        <button class="btn sm" onclick={() => { check.careKind = info.kind!; go('care') }}><Icon name="pin" size={18} />{info.find}</button>
      {/if}
      {#if !readOnly}
        <span class="grow"></span>
        {#if 'speechSynthesis' in window}<button class="icon-btn" aria-label={speaking ? 'Stop reading' : 'Read aloud'} onclick={speak}><Icon name={speaking ? 'stop' : 'speaker'} /></button>{/if}
        <button class="icon-btn" aria-label="Copy" onclick={copy}><Icon name="copy" /></button>
        <button class="icon-btn" aria-label="Helpful" aria-pressed={message.feedback === 'up'} onclick={() => rate('up')}><Icon name="up" /></button>
        <button class="icon-btn" aria-label="Not helpful" aria-pressed={message.feedback === 'down'} onclick={() => rate('down')}><Icon name="down" /></button>
      {/if}
    </div>
  </div>
</article>

<style>
  .answer { border: 1px solid var(--line); border-radius: 1rem; overflow: hidden; background: var(--surface); }
  .top { padding: 1.1rem; display: grid; gap: 0.9rem; }
  .scale { list-style: none; padding: 0; display: grid; grid-template-columns: repeat(5, 1fr); gap: 0.3rem; font-size: 0.82rem; color: var(--on-navy-2); }
  .scale i { display: block; height: 0.35rem; margin-bottom: 0.3rem; background: var(--c); opacity: 0.35; border-radius: 1px; }
  .scale .here { color: var(--on-navy); font-weight: 700; }
  .scale .here i { opacity: 1; }
  .body { padding: 1.1rem 1.25rem; display: grid; gap: 1rem; }
  .net { padding: 0.9rem 1.1rem; border-radius: var(--r); background: var(--tint); }
  summary { cursor: pointer; font-weight: 650; min-height: 1.75rem; }
  details ul { margin-top: 0.4rem; display: grid; gap: 0.35rem; }
  .actions { gap: 0.15rem; margin: 0 -0.5rem -0.25rem 0; }
</style>
