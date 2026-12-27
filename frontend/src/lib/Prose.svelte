<script lang="ts">
  import { parse } from './text.ts'
  let { text }: { text: string } = $props()
</script>

{#snippet line(row: ReturnType<typeof parse>[0]['rows'][0])}
  {#each row as s}{#if s.href}<a href={s.href} target="_blank" rel="noopener">{s.text}</a>{:else if s.bold}<strong>{s.text}</strong>{:else}{s.text}{/if}{/each}
{/snippet}

<div class="prose">
  {#each parse(text) as b}
    {#if b.list}
      <ul>{#each b.rows as r}<li>{@render line(r)}</li>{/each}</ul>
    {:else}
      {#each b.rows as r}<p>{@render line(r)}</p>{/each}
    {/if}
  {/each}
</div>

<style>
  .prose { display: grid; gap: 0.6rem; max-width: 68ch; }
  ul { display: grid; gap: 0.3rem; }
</style>
