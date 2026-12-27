<script lang="ts">
  import { attempt } from '../lib/api.ts'
  import { check, toast } from '../lib/app.svelte.ts'
  import { search, type Place } from '../lib/care.ts'
  import Icon from '../lib/Icon.svelte'
  import type { createMap } from '../lib/map.ts'
  import Segments from '../lib/Segments.svelte'

  const KIND = { ae: 'A&E', hosp: 'Hospital', pharm: 'Pharmacy', gp: 'GP surgery' }
  let postcode = $state('')
  let busy = $state(false)
  let failed = $state(false)
  let from = $state.raw<{ lat: number; lng: number; name: string } | null>(null)
  let places = $state.raw<Place[]>([])
  let picked = $state('')
  let mapEl: HTMLElement | undefined = $state()
  let map = $state.raw<ReturnType<typeof createMap> | null>(null)
  const shown = $derived(places.filter((p) => check.careKind === 'all' || p.kind === check.careKind).slice(0, 40))

  $effect(() => {
    if (!mapEl) return
    let gone = false
    import('../lib/map.ts').then(
      (m) => gone || (map = m.createMap(mapEl!, (id) => { picked = id; document.getElementById(id)?.scrollIntoView({ block: 'nearest' }) })),
      () => toast("The map couldn't load. The list still works.", true),
    )
    return () => { gone = true; map?.remove(); map = null }
  })
  $effect(() => { if (from) map?.show(from.lat, from.lng, shown) })

  async function find(lat: number, lng: number, name: string) {
    busy = true
    failed = false
    from = { lat, lng, name }
    places = []
    try {
      places = await search(lat, lng)
    } catch {
      failed = true
    }
    busy = false
  }
  function locate() {
    if (!navigator.geolocation) return toast("This browser can't share your location. Enter a postcode.", true)
    busy = true
    navigator.geolocation.getCurrentPosition(
      (p) => find(p.coords.latitude, p.coords.longitude, 'you'),
      () => { busy = false; toast('Location is off. Enter a postcode instead.', true) },
      { timeout: 10000, maximumAge: 300000 },
    )
  }
  const byPostcode = () =>
    attempt(async () => {
      const r = await fetch('https://api.postcodes.io/postcodes/' + encodeURIComponent(postcode.trim()))
      if (!r.ok) throw new Error("We couldn't find that postcode. Check it and try again.")
      const { result } = await r.json()
      await find(result.latitude, result.longitude, result.postcode)
    })
  const far = (km: number) => (km < 1 ? `${Math.round(km * 100) * 10} m` : `${km.toFixed(1)} km`)
</script>

<div class="page" style="--w: 72rem">
  <h1>Care nearby</h1>
  <div class="find">
    <form onsubmit={(e) => { e.preventDefault(); byPostcode() }}>
      <div class="field"><label for="postcode">UK postcode</label><input id="postcode" class="input" autocomplete="postal-code" required bind:value={postcode} placeholder="For example: LS1 4AP" /></div>
      <button class="btn gold" disabled={busy}>Search</button>
    </form>
    <button class="btn" disabled={busy} onclick={locate}><Icon name="pin" />Use my location</button>
  </div>
  <p class="small dim">Your location or postcode goes to OpenStreetMap's search and postcodes.io to find places. We don't store it.</p>
  <Segments label="Show" bind:value={check.careKind} options={[['all', 'All'], ['ae', 'A&E'], ['pharm', 'Pharmacies'], ['gp', 'GPs'], ['hosp', 'Other hospitals']]} />

  {#if from}
    <div class="split">
      <div class="map" bind:this={mapEl}></div>
      <div class="results" aria-live="polite">
        {#if busy}
          <div class="empty"><div class="spin"></div><p>Finding care near {from.name}</p></div>
        {:else if failed}
          <div class="empty"><h2>The map service is busy</h2><p>If you need help now, call 111, or 999 in an emergency.</p><div class="row fallback"><a class="btn gold" href="https://www.nhs.uk/nhs-services/services-near-you/" target="_blank" rel="noopener">Search on the NHS website</a><button class="btn" onclick={() => find(from!.lat, from!.lng, from!.name)}>Try again</button></div></div>
        {:else}
          {#each shown as p (p.id)}
            <article id={p.id} class={{ on: picked === p.id }}>
              <button class="name" onclick={() => { picked = p.id; map?.focus(p) }}><span class="dot {p.kind}"></span><strong class="grow">{p.name}</strong><span class="num">{far(p.km)}</span></button>
              <p class="small dim">{[KIND[p.kind], p.address].filter(Boolean).join(', ')}{#if p.hours}<br />Open: {p.hours}{/if}</p>
              <div class="row">
                <a class="btn sm" href="https://www.google.com/maps/dir/?api=1&destination={p.lat},{p.lng}" target="_blank" rel="noopener"><Icon name="route" size={18} />Directions</a>
                {#if p.phone}<a class="btn sm" href="tel:{p.phone.split(';')[0].replace(/[^\d+]/g, '')}"><Icon name="phone" size={18} />Call</a>{/if}
              </div>
            </article>
          {:else}
            <div class="empty"><h2>Nothing found</h2><p>Try "All" or another postcode.</p></div>
          {/each}
        {/if}
      </div>
    </div>
    <p class="small dim">Map data © OpenStreetMap contributors. It can be out of date, so call before you travel if you can. Not every A&E is marked, so in an emergency call 999.</p>
  {:else}
    <div class="empty"><h2>Where are you?</h2><p>Enter a postcode or share your location to see A&E departments, pharmacies and GP surgeries near you.</p></div>
  {/if}
</div>

<style>
  .page > :global(.seg) { justify-self: start; }
  .find { display: flex; flex-wrap: wrap; align-items: end; gap: 0.75rem; }
  form { display: flex; align-items: end; gap: 0.5rem; }
  form .input { max-width: 14rem; }
  .fallback { justify-content: center; margin-top: 1rem; }
  .split { display: grid; gap: 1rem; }
  .map { height: 19rem; border-radius: var(--r); background: var(--tint); z-index: 0; }
  .results { display: grid; align-content: start; }
  article { display: grid; gap: 0.35rem; padding: 0.9rem 0.75rem; border-bottom: 1px solid var(--line); border-radius: 0.5rem 0.5rem 0 0; }
  article.on { background: var(--tint); }
  .name { display: flex; align-items: center; gap: 0.6rem; min-height: 1.75rem; padding: 0; border: 0; background: none; text-align: left; }
  .dot { width: 0.85rem; height: 0.85rem; border-radius: 50%; flex: none; }
  .dot, .map :global(.pin) { background: var(--k); }
  .ae, .map :global(.ae) { --k: #d23b41; }
  .hosp, .map :global(.hosp) { --k: #e07b1c; }
  .pharm, .map :global(.pharm) { --k: #1f9d6d; }
  .gp, .map :global(.gp) { --k: #4a6fb5; }
  .map :global(.pin) { border: 3px solid #fff; border-radius: 50%; box-shadow: 0 1px 5px rgb(0 0 0 / 0.45); }
  .map :global(.pin.on) { outline: 4px solid var(--gold); }
  .map :global(.you) { --k: #0d1526; border-radius: 3px; }
  @media (min-width: 60rem) {
    .split { grid-template-columns: 1.35fr 1fr; }
    .map { height: 34rem; position: sticky; top: 1rem; }
    .results { max-height: 34rem; overflow-y: auto; }
  }
</style>
