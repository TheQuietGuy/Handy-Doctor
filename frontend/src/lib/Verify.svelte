<script lang="ts">
  import { api, attempt } from './api.ts'
  import { app, toast } from './app.svelte.ts'
  let { text }: { text: string } = $props()
  let busy = $state(false)

  async function resend() {
    busy = true
    await attempt(async () => {
      await api('/api/accounts/resend-verification', { method: 'POST' })
      toast('Link sent. Check your inbox and spam folder.')
    })
    busy = false
  }
</script>

<div class="note"><span class="grow"><strong>{text}</strong> We sent a link to {app.user?.email}.</span><button class="btn sm gold" disabled={busy} onclick={resend}>Send it again</button></div>
