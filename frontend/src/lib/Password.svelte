<script lang="ts">
  import Icon from './Icon.svelte'
  import { PW_RULES } from './text.ts'
  let { value = $bindable(''), label, isNew = false }: { value?: string; label: string; isNew?: boolean } = $props()
  let shown = $state(false)
  const id = $props.id()
</script>

<div class="field">
  <label for={id}>{label}</label>
  <div class="wrap">
    <input {id} class="input" type={shown ? 'text' : 'password'} bind:value required autocomplete={isNew ? 'new-password' : 'current-password'} aria-describedby={isNew ? id + 'r' : undefined} />
    <button type="button" class="icon-btn" aria-label={shown ? 'Hide password' : 'Show password'} onclick={() => (shown = !shown)}><Icon name={shown ? 'eyeoff' : 'eye'} /></button>
  </div>
  {#if isNew}
    <ul id={id + 'r'}>
      {#each PW_RULES as [name, ok]}<li class={{ ok: ok(value) }}><Icon name={ok(value) ? 'check' : 'plus'} size={16} />{name}<span class="sr">{ok(value) ? ', done' : ', needed'}</span></li>{/each}
    </ul>
  {/if}
</div>

<style>
  .wrap { position: relative; }
  .wrap .input { padding-right: 3.2rem; }
  .wrap button { position: absolute; right: 0.15rem; top: 0.1rem; }
  ul { list-style: none; padding: 0.2rem 0 0; display: grid; grid-template-columns: 1fr 1fr; gap: 0.2rem 0.75rem; font-size: 0.9rem; color: var(--ink-2); }
  li { display: flex; align-items: center; gap: 0.35rem; }
  li.ok { color: var(--good); }
</style>
