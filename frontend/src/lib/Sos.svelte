<script lang="ts">
  import { app, go, check, toast } from './app.svelte.ts'
  import Icon from './Icon.svelte'
  import Sheet from './Sheet.svelte'

  function copyLocation() {
    if (!navigator.geolocation) return toast("This browser can't share your location.", true)
    navigator.geolocation.getCurrentPosition(
      async ({ coords }) => {
        const where = `${coords.latitude.toFixed(5)}, ${coords.longitude.toFixed(5)}`
        await navigator.clipboard.writeText(`My location: ${where} https://maps.google.com/?q=${where.replace(' ', '')}`).then(
          () => toast('Location copied'),
          () => toast(`Your location is ${where}`),
        )
      },
      () => toast('Location is off. Tell the call handler your address or a landmark.', true),
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }
</script>

<Sheet bind:open={app.sos} title="Get help now">
  <div class="numbers">
    <a class="press first" href="tel:999"><b>999</b><span>Someone's life is at risk</span><Icon name="phone" /></a>
    <a class="press" href="tel:111"><b>111</b><span>Urgent, but not life-threatening. Mental health crisis too.</span><Icon name="phone" /></a>
    <a class="press" href="tel:116123"><b>116 123</b><span>Samaritans, free at any time</span><Icon name="phone" /></a>
    <a class="press" href="sms:85258?body=SHOUT"><b>85258</b><span>Text SHOUT for support</span><Icon name="chat" /></a>
  </div>
  <details>
    <summary>When to call 999</summary>
    <ul>
      <li>Chest pain that doesn't go away, or spreads to the arm, neck, jaw or back</li>
      <li>Face drooping, arm weakness or slurred speech, even if it has stopped</li>
      <li>Severe trouble breathing, or blue or grey lips</li>
      <li>Heavy bleeding that won't stop</li>
      <li>Someone who can't be woken, or a floppy baby</li>
      <li>A rash that doesn't fade under a glass, with a fever</li>
      <li>Swelling of the lips, face or throat</li>
      <li>Swallowing something harmful, or too much medicine</li>
    </ul>
  </details>
  <div class="row">
    <button class="btn" onclick={copyLocation}><Icon name="copy" />Copy my location</button>
    <button class="btn" onclick={() => { check.careKind = 'ae'; app.sos = false; go('care') }}><Icon name="pin" />Nearest A&E</button>
  </div>
  <p class="small dim">UK numbers. Elsewhere, call your local emergency number (112 works across Europe).</p>
</Sheet>

<style>
  .numbers { display: grid; gap: 0.5rem; }
  .numbers a { display: grid; grid-template-columns: 5.6rem 1fr auto; align-items: center; gap: 0.75rem; min-height: 3.6rem; padding: 0.5rem 1rem; border-radius: var(--r); background: var(--navy); color: var(--on-navy); text-decoration: none; line-height: 1.25; transition: transform 0.12s ease-out; }
  .numbers a.first { background: var(--emergency); color: #fff; min-height: 4.4rem; }
  b { font-size: 1.3rem; white-space: nowrap; }
  .first b { font-size: 1.9rem; }
  summary { font-weight: 650; cursor: pointer; padding: 0.4rem 0; }
  li { margin: 0.25rem 0; }
</style>
