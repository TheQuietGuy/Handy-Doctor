<script lang="ts">
  import { icons, type IconName } from './icons.ts'
  let { name, size = 20 }: { name: IconName; size?: number } = $props()
</script>

<!-- eslint-disable-next-line svelte/no-at-html-tags: fixed shapes from icons.ts, never user text -->
<svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{@html icons[name]}</svg>
