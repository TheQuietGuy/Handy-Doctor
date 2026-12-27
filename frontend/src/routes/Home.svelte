<script lang="ts">
  import { app, check, go } from '../lib/app.svelte.ts'
  import Chart from '../lib/Chart.svelte'
  import Icon from '../lib/Icon.svelte'
  import { LEVELS, type Level } from '../lib/levels.ts'
  import Sign from '../lib/Sign.svelte'
  import { soundsUrgent } from '../lib/text.ts'

  let warned = false
  function start() {
    // Emergency words show the numbers straight away, with no sign-in. A second press carries on.
    if (soundsUrgent(check.draft) && !warned) app.sos = warned = true
    else {
      check.start = !!check.draft.trim()
      go('chat')
    }
  }

  // What the app really answers for these three checks.
  const examples: { say: string; asked: [string, string][]; level: Level; why: string }[] = [
    { say: 'Sore throat for two days', level: 'pharmacy', why: 'A pharmacist can check it and, for people aged 5 and over, treat it without a GP appointment.',
      asked: [['High temperature, or hot and shivery?', 'No'], ['Very unwell or confused?', 'No']] },
    { say: 'Tummy pain since this morning', level: 'urgent', why: 'Pain in the lower right of the tummy can be appendicitis.',
      asked: [['Has the pain moved to the lower right?', 'Yes'], ['Unable to keep fluids down for more than a day?', 'No']] },
    { say: 'Chest pain spreading to my left arm', level: 'emergency', why: 'Chest pain that spreads can be a heart attack. There are no questions first, only the number to call.', asked: [] },
  ]
  let ex = $state(0)
  const now = $derived(examples[ex])

  const neck = { yes: ['emergency', 'A stiff neck with a headache can be meningitis.'], unsure: ['urgent', "It's safer to have someone check."], no: ['self_care', "Rest and drink water. It also lists the signs that mean you shouldn't wait."] } as const
  let stiff = $state<keyof typeof neck>('unsure')

  const day = (ago: number) => new Date(Date.now() - ago * 864e5).toLocaleDateString('sv')
  const sample = [[13, 7], [11, 8], [10, 6], [8, 6], [6, 5], [4, 4], [3, 4], [1, 2]].map(([ago, value]) => ({ date: day(ago), value }))

  let postcode = $state('')
  const places: [Level, string, string][] = [
    ['self_care', 'Rest, fluids and simple remedies, with the signs to watch for.', 'A runny nose for two days'],
    ['pharmacy', 'In England, pharmacists can treat seven common conditions without a GP appointment.', 'Earache, a sore throat, an infected insect bite'],
    ['gp', 'Worth a professional look in the next few days.', 'A cough that has lasted four weeks'],
    ['urgent', "Call NHS 111 or your surgery today. Don't wait to see if it passes.", 'Tummy pain settling in the lower right'],
    ['emergency', 'Someone may be in danger now.', 'Chest pain, stroke signs, severe bleeding'],
  ]
  const faq = [
    ['Is this a replacement for a doctor?', "No. It helps you decide how soon to get care and what to say when you do. It can't examine you and it doesn't diagnose."],
    ['Where does the advice come from?', "Our own short guides, based on NHS web pages. Each answer links to the page behind it so you can read the original. HandyDoctor isn't part of the NHS and isn't endorsed by it."],
    ['Has a clinician approved it?', 'Not yet. We test every change against 45 example cases that we wrote ourselves, and a missed emergency stops the release. That is not the same as a clinical review, so use your own judgement and call 111 if you are worried.'],
    ['Can I use it for my child?', 'Yes. Choose "My child" and give their age. Children get extra questions, and babies under 3 months with a temperature are always sent for help the same day.'],
    ['What does it cost?', "It's free. You need an account so your checks and journal are there when you come back."],
  ]
</script>

<div class="home">
  <section class="hero board">
    <div class="wrap">
      <div class="lead">
        <h1>Know how urgent it is.</h1>
        <p>Tell us what's wrong. We'll ask a few questions and point you to the right place for help.</p>
        <form onsubmit={(e) => { e.preventDefault(); start() }}>
          <label for="say">What's bothering you?</label>
          <textarea id="say" class="input" rows="2" maxlength="4000" placeholder="For example: my ear has been hurting since yesterday" bind:value={check.draft}></textarea>
          <button class="btn gold">Check my symptoms</button>
        </form>
      </div>
      <div class="directory" role="img" aria-label="Signs pointing to the five places we can send you: home, a pharmacist, your GP, help today, or 999">
        {#each places as [level]}<Sign {level} />{/each}
      </div>
    </div>
  </section>

  <section class="wrap example">
    <div class="stack">
      <h2>See what it does</h2>
      <p>Pick an example. These are the app's real answers.</p>
      <div class="stack picks">
        {#each examples as e, i}<button class="opt" aria-pressed={ex === i} onclick={() => (ex = i)}>{e.say}</button>{/each}
      </div>
    </div>
    <div class="result panel" aria-live="polite">
      {#key ex}
        <div class="show">
          {#each now.asked as [q, a]}<p class="ask"><span>{q}</span><strong>{a}</strong></p>{:else}<p class="ask"><span>No questions. The warning sign is already there.</span></p>{/each}
          <Sign level={now.level} big />
          <p>{now.why}</p>
        </div>
      {/key}
    </div>
  </section>

  <section class="wrap">
    <h2>Five places, one answer</h2>
    <dl class="places">
      {#each places as [level, what, eg]}
        <div style="--c: var(--{level})"><dt><Icon name={LEVELS[level].icon} size={26} />{LEVELS[level].label}</dt><dd>{what}</dd><dd class="dim">{eg}</dd></div>
      {/each}
    </dl>
  </section>

  <section class="unsure">
    <div class="wrap">
      <h2>“Not sure” is a real answer</h2>
      <p class="q">You have a headache. Do you have a stiff neck, or does light hurt your eyes?</p>
      <div class="row">
        {#each [['yes', 'Yes'], ['no', 'No'], ['unsure', 'Not sure']] as const as [v, text]}<button class="opt" aria-pressed={stiff === v} onclick={() => (stiff = v)}>{text}</button>{/each}
      </div>
      <div class="then" aria-live="polite"><Sign level={neck[stiff][0]} /><p>{neck[stiff][1]}</p></div>
    </div>
  </section>

  <section class="wrap gp">
    <div class="paper" role="img" aria-label="Sample of a printed GP summary">
      <h3>Symptom summary for my GP</h3>
      <p class="tag">Sample</p>
      <p><b>What's happening</b><br />Headache on one side for three days. Worse in bright rooms.</p>
      <p><b>Background</b><br />Asthma. Allergic to penicillin.</p>
      <p><b>Warning signs asked about</b><br />Not sure: does light hurt your eyes?<br />No: face drooping, arm weakness, slurred speech</p>
      <p><b>Advice given</b><br />Get help today.</p>
    </div>
    <div class="stack">
      <h2>Ten minutes with your GP goes quickly</h2>
      <p>Print one page with your symptoms in your own words, the warning signs you did and didn't have, your medicines and the last two weeks of your journal.</p>
      <p>It follows the order that clinicians use when they hand over a patient.</p>
    </div>
  </section>

  <section class="wrap trend">
    <h2>“Since when?” is easier with a record</h2>
    <p>Log how bad it is from 1 to 10. The journal shows whether you're getting better or worse.</p>
    <Chart points={sample} days={14} label="Sample journal: back pain falling from 8 to 2 over two weeks" />
    <p class="dim small">Sample data: back pain over two weeks</p>
  </section>

  <section class="wrap near">
    <h2>Find help near you</h2>
    <p>See A&E departments, pharmacies and GP surgeries near any UK postcode, with directions and phone numbers. You don't need an account.</p>
    <a class="btn gold" href="#/care"><Icon name="pin" />Find care nearby</a>
  </section>

  <section class="board safety">
    <div class="wrap">
      <h2>When in doubt, it sends you sooner</h2>
      <div class="cols">
        <p>Fixed warning-sign rules, based on NHS pages, look at everything you write. They can make the advice more urgent. Nothing can make it less urgent.</p>
        <p>If your symptom isn't covered by our guides, we say so and send you to a person instead of guessing.</p>
        <p>Every answer lists the signs that mean you should get help sooner, and a check-in later asks how you are.</p>
      </div>
      <div class="phones">
        <a class="press" href="tel:999"><b>999</b>Life at risk</a>
        <a class="press" href="tel:111"><b>111</b>Urgent, not life-threatening</a>
        <a class="press" href="tel:116123"><b>116 123</b>Samaritans, day or night</a>
      </div>
      <p class="dim">If you've opened HandyDoctor before, these numbers show even with no signal.</p>
    </div>
  </section>

  <section class="wrap data">
    <h2>Your health data stays yours</h2>
    <ul>
      <li><strong>Take it with you.</strong> Get everything we hold in one file.</li>
      <li><strong>Delete it.</strong> One check, one journal entry or the whole account.</li>
      <li><strong>No ads, no trackers.</strong> The page loads nothing from advertising or analytics companies.</li>
    </ul>
  </section>

  <section class="wrap faq">
    <h2>Questions</h2>
    <div>{#each faq as [q, a]}<details><summary>{q}</summary><p>{a}</p></details>{/each}</div>
  </section>

  <section class="wrap last">
    <h2>Not sure if it's serious?</h2>
    <a class="btn gold" href="#/chat">Check my symptoms</a>
  </section>

  <footer class="board">
    <div class="wrap">
      <p>HandyDoctor gives general health information. It isn't a medical device, a diagnosis or a replacement for a healthcare professional.</p>
      <nav aria-label="Footer"><a href="#/care">Care nearby</a><a href="#/login">Sign in</a><a href="#/register">Create an account</a></nav>
    </div>
  </footer>
</div>

<style>
  .home { --gap: clamp(4rem, 9vw, 7rem); font-size: 1.08rem; }
  .wrap { width: min(100% - 2.5rem, 68rem); margin-inline: auto; }
  section { margin-bottom: var(--gap); }
  h2 { font-size: clamp(1.7rem, 1.2rem + 2.2vw, 2.7rem); letter-spacing: -0.02em; line-height: 1.08; }
  section p { max-width: 60ch; }

  .hero { margin-top: -1px; padding: clamp(2rem, 5vw, 4.5rem) 0 clamp(2.5rem, 6vw, 5rem); }
  .hero .wrap { display: grid; gap: 2.5rem; }
  .hero h1 { font-size: clamp(2.6rem, 1.4rem + 5.4vw, 5rem); line-height: 0.98; letter-spacing: -0.035em; font-weight: 780; }
  .lead { display: grid; gap: 1.25rem; align-content: center; }
  .lead > p { color: var(--on-navy-2); font-size: 1.2rem; max-width: 34ch; }
  .lead form { display: grid; gap: 0.6rem; justify-items: start; max-width: 32rem; }
  .lead label { font-weight: 650; }
  .lead textarea { min-height: 0; border-color: transparent; }
  .lead .btn { min-height: 3.3rem; padding-inline: 1.6rem; font-size: 1.1rem; }
  .directory { display: grid; gap: 0.55rem; align-content: center; }
  .directory :global(.sign) { min-height: 3.9rem; font-size: 1.15rem; animation: point 0.7s cubic-bezier(0.2, 0.9, 0.3, 1) backwards; }
  .directory :global(.sign:nth-child(2)) { animation-delay: 0.06s; }
  .directory :global(.sign:nth-child(3)) { animation-delay: 0.12s; }
  .directory :global(.sign:nth-child(4)) { animation-delay: 0.18s; }
  .directory :global(.sign:nth-child(5)) { animation-delay: 0.24s; }
  @keyframes point { from { translate: -2.5rem 0; opacity: 0; } }

  .example { display: grid; gap: 2rem; align-items: center; }
  .picks { gap: 0.5rem; }
  .result { padding: 1.5rem; min-height: 20.5rem; display: grid; align-content: center; }
  .show { display: grid; gap: 1rem; animation: rise 0.3s cubic-bezier(0.2, 0.9, 0.3, 1); }
  .ask { display: flex; justify-content: space-between; gap: 1rem; padding-bottom: 0.7rem; border-bottom: 1px solid var(--line); }

  .places { margin-top: 1.75rem; }
  .places div { display: grid; gap: 0.2rem 2rem; padding: 1.15rem 0; border-top: 1px solid var(--line); }
  .places dt { display: flex; align-items: center; gap: 0.75rem; font-size: 1.2rem; font-weight: 700; }
  .places dt :global(svg) { padding: 0.55rem; width: 2.75rem; height: 2.75rem; border-radius: 0.5rem; background: var(--c); color: #0f172a; }
  .places div:last-child dt :global(svg) { color: #fff; }

  .unsure { background: var(--tint); padding: clamp(3rem, 7vw, 5.5rem) 0; }
  .unsure .wrap { display: grid; gap: 1.25rem; }
  .q { font-size: 1.25rem; }
  .then { display: grid; gap: 0.8rem 1.5rem; align-items: center; min-height: 6.5rem; }

  .gp { display: grid; gap: 2.5rem; align-items: center; }
  .paper { position: relative; padding: 1.75rem; background: #fff; color: #0f172a; box-shadow: var(--shadow); display: grid; gap: 0.8rem; font-size: 0.98rem; line-height: 1.45; }
  .paper .tag { position: absolute; top: 1.75rem; right: 1.75rem; color: #475569; }
  .paper h3 { padding-right: 4rem; font-size: 1.2rem; }

  .trend { display: grid; gap: 1rem; }
  .near { display: grid; gap: 1.1rem; justify-items: start; }

  .safety { padding: clamp(3rem, 7vw, 5.5rem) 0; }
  .safety .wrap { display: grid; gap: 2rem; }
  .cols { display: grid; gap: 1.25rem 2.5rem; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); }
  .phones { display: grid; gap: 0.25rem 2.5rem; grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr)); }
  .phones a { padding: 0.6rem 0; text-decoration: none; transition: transform 0.12s ease-out; }
  .phones b { display: block; font-size: clamp(2.4rem, 1.6rem + 2.6vw, 3.6rem); line-height: 1.05; letter-spacing: -0.02em; color: var(--gold); }
  .phones a:hover b { text-decoration: underline; text-decoration-thickness: 3px; }

  .data { display: grid; gap: 1.25rem; }
  .data ul { list-style: none; padding: 0; display: grid; gap: 0.8rem; }
  .faq { display: grid; gap: 1.25rem; }
  details { border-top: 1px solid var(--line); }
  summary { padding: 1rem 0; font-weight: 650; cursor: pointer; }
  details p { padding-bottom: 1.2rem; }
  .last { display: grid; gap: 1.25rem; justify-items: start; }
  footer { padding: 2.25rem 0; font-size: 0.95rem; }
  footer .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 1.25rem 3rem; }
  footer p { max-width: 52ch; color: var(--on-navy-2); }
  footer nav { display: flex; flex-wrap: wrap; gap: 0.25rem 1.5rem; }
  footer nav a { padding: 0.35rem 0; }

  @media (min-width: 54rem) {
    .hero .wrap { grid-template-columns: 1.15fr 1fr; gap: 4rem; }
    .example { grid-template-columns: 1fr 1.25fr; gap: 4rem; }
    .places div { grid-template-columns: 19rem 1fr 15rem; align-items: center; }
    .then { grid-template-columns: 22rem 1fr; min-height: 4rem; }
    .gp { grid-template-columns: 1fr 1.1fr; gap: 5rem; }
    .data { grid-template-columns: 1fr 1.4fr; gap: 4rem; }
    .faq { grid-template-columns: 1fr 2.2fr; gap: 4rem; }
  }
</style>
