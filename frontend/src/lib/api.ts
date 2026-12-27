import { app, check, go, toast, type Session, type User } from './app.svelte.ts'

let token: string | null = null
let refreshing: Promise<boolean> | null = null

export const setToken = (t: string | null) => (token = t)

type Opts = { method?: string; body?: unknown }

function message(d: { detail?: unknown } | null, status: number) {
  if (typeof d?.detail === 'string') return d.detail
  if (Array.isArray(d?.detail)) return d.detail.map((x) => String(x.msg ?? '').replace(/^Value error, /, '')).join(' ') || 'Please check the form.'
  return `Something went wrong (error ${status}). Please try again.`
}

const send = (path: string, { method = 'GET', body }: Opts) =>
  fetch(path, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token && { Authorization: 'Bearer ' + token }) },
    body: body === undefined ? undefined : JSON.stringify(body),
  }).catch(() => {
    throw new Error("Can't reach HandyDoctor. Check your connection and try again.")
  })

export async function api<T = unknown>(path: string, opts: Opts = {}): Promise<T> {
  let r = await send(path, opts)
  if (r.status === 401 && token && path !== '/api/accounts/login') {
    // A wrong current password is also a 401, so only a failed refresh means signed out.
    if (await refresh()) r = await send(path, opts)
    else {
      signedOut()
      go('login')
      throw new Error('You were signed out. Please sign in again.')
    }
  }
  if (r.status === 429) {
    const d = await r.json().catch(() => ({}))
    const secs = d.retry_after
    if (!secs) throw new Error(message(d, 429))
    throw new Error(`Too many requests. Try again in ${secs >= 90 ? Math.ceil(secs / 60) + ' minutes' : secs + ' seconds'}.`)
  }
  if (r.status === 204) return undefined as T
  const d = await r.json().catch(() => null)
  if (!r.ok) throw new Error(message(d, r.status))
  return d
}

/** One refresh at a time: each one replaces the cookie, so two together would sign the user out. */
export function refresh() {
  return (refreshing ??= fetch('/api/accounts/token/refresh', { method: 'POST' })
    .then(async (r) => {
      if (r.ok) token = (await r.json()).access_token
      return r.ok
    })
    .catch(() => false)
    .finally(() => (refreshing = null)))
}

export function signedOut() {
  token = null
  app.user = null
  app.isAdmin = false
}

export async function loadUser() {
  app.user = await api<User>('/api/accounts/me')
  // There is no "am I an admin" field, so ask for something only admins can see.
  api('/api/admin/stats').then(() => (app.isAdmin = true), () => (app.isAdmin = false))
}

/** Run an action and show its error as a toast. Returns undefined if it failed. */
export async function attempt<T>(fn: () => Promise<T>): Promise<T | undefined> {
  try {
    return await fn()
  } catch (e) {
    toast((e as Error).message, true)
  }
}

/** Open a saved check in the chat and ask how they are now. */
export async function openSession(id: string) {
  check.session = await api<Session>(`/api/chat/sessions/${id}`)
  check.askHow = check.session.messages.some((m) => m.role === 'assistant')
  go('chat')
}
