<script lang="ts">
  import type { Snippet } from 'svelte'
  import Icon from './Icon.svelte'
  import { project, rubber, spring, type Spring } from './spring.ts'

  let { open = $bindable(false), title, children }: { open?: boolean; title: string; children: Snippet } = $props()

  let el: HTMLDialogElement
  let y = 0
  let hidden = 0 // distance to fully closed
  let anim: Spring | undefined
  const id = $props.id()

  function paint(v: number) {
    y = v
    const shown = Math.max(0, Math.min(1, 1 - v / hidden))
    el.style.translate = `0 ${v}px`
    el.style.setProperty('--shown', String(Math.min(1, shown * 2)))
  }

  $effect(() => {
    // The native dialog handles focus, Escape and making the page behind inert.
    if (open && !el.open) {
      el.showModal()
      hidden = innerWidth < 736 ? el.offsetHeight + 24 : 60
      paint(hidden)
    }
    if (el.open) slide(!open)
  })

  function slide(closing: boolean, velocity = 0) {
    anim?.stop()
    anim = spring({
      from: y, to: closing ? hidden : 0, velocity, response: closing ? 0.28 : 0.36,
      damping: !closing && velocity ? 0.8 : 1, // bounce only after a flick
      update: paint, done: () => closing && el.close(),
    })
  }

  // Drag down to dismiss. Follows the finger 1:1, then continues at its speed.
  let start: { y: number; at: number } | null = null
  let trail: { y: number; t: number }[] = []
  function down(e: PointerEvent) {
    if ((e.target as Element).closest('button')) return
    anim?.stop()
    start = { y: e.clientY, at: y }
    trail = []
    ;(e.currentTarget as Element).setPointerCapture(e.pointerId)
  }
  function move(e: PointerEvent) {
    if (!start) return
    const to = start.at + e.clientY - start.y
    paint(to < 0 ? rubber(to, el.offsetHeight) : to)
    trail = [...trail.slice(-5), { y: e.clientY, t: e.timeStamp }]
  }
  function up() {
    if (!start) return
    start = null
    const [a, b] = [trail[0], trail.at(-1)]
    const v = a && b && b.t > a.t ? ((b.y - a.y) / (b.t - a.t)) * 1000 : 0
    if (y + project(v) > hidden * 0.45) {
      open = false
      slide(true, v)
    } else slide(false, v)
  }
</script>

<dialog
  bind:this={el}
  aria-labelledby={id}
  oncancel={(e) => { e.preventDefault(); open = false }}
  onclick={(e) => e.target === el && (open = false)}
>
  <!-- svelte-ignore a11y_no_static_element_interactions: dragging is an extra; the Close button and Escape do the same -->
  <div class="head" onpointerdown={down} onpointermove={move} onpointerup={up} onpointercancel={up}>
    <h2 {id}>{title}</h2>
    <button class="icon-btn" aria-label="Close" onclick={() => (open = false)}><Icon name="x" /></button>
  </div>
  <div class="body">{@render children()}</div>
</dialog>

<style>
  dialog {
    width: min(100%, 32rem); max-width: none; max-height: min(90dvh, 48rem); margin: auto auto 0; padding: 0; border: 0; overflow: auto;
    border-radius: 1.1rem 1.1rem 0 0; background: var(--surface); color: var(--ink); box-shadow: var(--shadow);
  }
  dialog::backdrop { background: rgb(8 13 26 / 0.55); }
  .head { display: flex; align-items: center; justify-content: space-between; gap: 1rem; padding: 1.1rem 0.75rem 0.5rem 1.35rem; touch-action: none; cursor: grab; user-select: none; }
  .head:active { cursor: grabbing; }
  .body { padding: 0.4rem 1.35rem max(1.5rem, env(safe-area-inset-bottom)); display: grid; gap: 1.1rem; }
  @media (min-width: 46rem) {
    dialog { margin: auto; border-radius: 1.1rem; opacity: var(--shown); }
  }
</style>
