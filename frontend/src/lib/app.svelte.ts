import type { Kind, Level } from './levels.ts'

export type User = {
  id: string; email: string; full_name: string; date_of_birth: string | null; gender: string | null; country: string | null
  is_email_verified: boolean; auth_provider: 'local' | 'google'
}
export type Context = {
  who: 'me' | 'child' | 'other'; age_years?: number; duration?: string; severity?: string; background?: string
  red_flags: Record<string, boolean>; unsure: string[]
}
export type Reason = { id: string; level: Level; reason: string; source: string }
export type Message = {
  id: string; role: 'user' | 'assistant'; content: string; created_at: string; care_level: Level | null
  citations: { source: string; url: string | null }[]; reasons: Reason[]; feedback: 'up' | 'down' | null
  context: Context | null; answers: { text: string; answer: 'yes' | 'no' | 'unsure' }[]
}
export type Session = { id: string; title: string; message_count: number; created_at: string; updated_at: string; messages: Message[] }
export type Entry = { id: string; symptom: string; severity: number; notes: string | null; recorded_at: string }

export const app = $state({
  user: null as User | null,
  isAdmin: false,
  ready: false, // the saved session has been checked
  online: navigator.onLine,
  sos: false,
  toast: null as { text: string; bad: boolean } | null,
  route: 'home',
  params: new URLSearchParams(),
  next: null as string | null, // where to go after signing in
})

export type Interview = {
  text: string; step: number; who: Context['who']; age: number | null; duration?: string; severity?: string
  questions: { id: string; text: string }[]; answers: Record<string, 'yes' | 'no' | 'unsure'>; background: string
}

/** The check in progress. It lives here so moving between pages, or signing in, does not lose it. */
export const check = $state({
  draft: '', // text waiting to be sent, for example typed before signing in
  start: false, // send the draft as soon as the check page opens
  session: null as Session | null,
  interview: null as Interview | null,
  askHow: false,
  careKind: 'all' as Kind | 'all',
})

let timer = 0
export function toast(text: string, bad = false) {
  app.toast = { text, bad }
  clearTimeout(timer)
  timer = window.setTimeout(() => (app.toast = null), bad ? 6000 : 3000)
}

/** Two forms are in use: "#/journal" in the app, and "#reset&token=..." in emails already sent. */
function readHash() {
  const [name, ...rest] = location.hash.replace(/^#\/?/, '').split('&')
  app.route = name || 'home'
  app.params = new URLSearchParams(rest.join('&'))
}
readHash()
addEventListener('hashchange', readHash)
addEventListener('online', () => (app.online = true))
addEventListener('offline', () => (app.online = false))

export const go = (route: string) => (location.hash = '/' + route)
