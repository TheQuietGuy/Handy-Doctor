<script lang="ts" generics="T extends string | number">
  let { value = $bindable(), options, label, onpick }: { value: T; options: [T, string][]; label: string; onpick?: (v: T) => void } = $props()
</script>

<div class="seg" role="group" aria-label={label}>
  {#each options as [v, text]}
    <button aria-pressed={v === value} onclick={() => { value = v; onpick?.(v) }}>{text}</button>
  {/each}
</div>

<style>
  .seg { display: inline-flex; max-width: 100%; overflow-x: auto; padding: 0.2rem; border-radius: var(--r); background: var(--tint); }
  button { min-height: 2.4rem; padding: 0.25rem 0.85rem; border: 0; border-radius: 0.6rem; background: none; font-weight: 600; white-space: nowrap; color: var(--ink-2); transition: background-color 0.2s, color 0.2s; }
  button:hover { color: var(--ink); }
  button[aria-pressed='true'] { background: var(--navy); color: var(--on-navy); }
</style>
