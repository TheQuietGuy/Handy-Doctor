<script lang="ts">
  // A direction plate, like the ones on a hospital corridor wall.
  import Icon from './Icon.svelte'
  import { LEVELS, type Level } from './levels.ts'
  let { level, text, big = false }: { level: Level; text?: string; big?: boolean } = $props()
</script>

<span class={['sign', level, { big }]} style="--c: var(--{level})">
  <Icon name={LEVELS[level].icon} size={big ? 30 : 22} />
  <span>{text ?? LEVELS[level].label}</span>
</span>

<style>
  .sign {
    display: flex; align-items: center; gap: 0.65rem; width: 100%; min-height: 3rem;
    padding: 0.5rem 2.1rem 0.5rem 1rem; background: var(--c); color: #0f172a; font-weight: 700; line-height: 1.15; text-align: left;
    clip-path: polygon(0.5rem 0, calc(100% - 1.35rem) 0, 100% 50%, calc(100% - 1.35rem) 100%, 0.5rem 100%, 0 calc(100% - 0.5rem), 0 0.5rem);
  }
  .emergency { color: #fff; }
  .big { min-height: 4.4rem; font-size: clamp(1.2rem, 1rem + 1.2vw, 1.6rem); letter-spacing: -0.01em; }
</style>
