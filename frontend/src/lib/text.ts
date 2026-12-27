export type Span = { text: string; bold?: boolean; href?: string }
export type Block = { list: boolean; rows: Span[][] }

const spans = (line: string): Span[] =>
  line
    .split(/(\*\*.+?\*\*|\[[^\]]+\]\(https?:\/\/[^)\s]+\))/)
    .filter(Boolean)
    .map((part) => {
      const link = /^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/.exec(part)
      if (link) return { text: link[1], href: link[2] }
      return part.startsWith('**') ? { text: part.slice(2, -2), bold: true } : { text: part }
    })

/** The small part of Markdown that answers use, as data. It is rendered as text, never as HTML. */
export function parse(src: string): Block[] {
  const out: Block[] = []
  for (const raw of src.split('\n')) {
    const line = raw.replace(/\p{Extended_Pictographic}\uFE0F?\s*/gu, '').trim()
    if (!line) {
      out.push({ list: false, rows: [] })
      continue
    }
    const item = /^(?:[-*•]|\d+[.)])\s+(.*)$/.exec(line)
    const last = out.at(-1)
    const block = last && last.list === !!item && last.rows.length ? last : { list: !!item, rows: [] }
    if (block !== last) out.push(block)
    block.rows.push(spans(item ? item[1] : line.replace(/^#{1,4}\s+/, '')))
  }
  return out.filter((b) => b.rows.length)
}

const NET = /^\*\*(Get help|Call 999)\b/m

/**
 * Split an answer into the advice and its "get help sooner if" part, which gets its own box.
 * Drops what the page already shows: the level as a heading, and the disclaimer.
 */
export function splitAnswer(content: string, label: string) {
  const body = content.split('⚕️')[0].replaceAll(`**${label}.**`, '').trim()
  const at = body.search(NET)
  return at < 0 ? { advice: body, net: '' } : { advice: body.slice(0, at).trim(), net: body.slice(at) }
}

export const plain = (s: string) => s.replace(/\*\*|\p{Extended_Pictographic}\uFE0F?/gu, '').replace(/\[([^\]]+)\]\([^)]+\)/g, '$1').trim()

/**
 * Words that should show the emergency numbers at once, before any sign-in or question.
 * shortcut: a short list that ignores "no chest pain", the server's full rules decide the actual answer.
 */
const NOW =
  /chest pain|heart attack|can'?t breathe|cannot breathe|not breathing|struggling to breathe|stroke|slurred speech|face.{0,12}droop|unconscious|unresponsive|won'?t wake|seizure|overdose|too many (tablets|pills)|swallowed (bleach|a battery)|severe bleeding|(cough\w*|vomit\w*) (up )?blood|suicid|kill (myself|himself|herself)|end my life|want to die|floppy/i
export const soundsUrgent = (text: string) => NOW.test(text.replaceAll('’', "'"))

/** The API can return times without a zone; they are UTC. */
export const toDate = (s: string) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : s + 'Z')
export const fmtDate = (s: string | Date, o: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'short', year: 'numeric' }) =>
  (typeof s === 'string' ? toDate(s) : s).toLocaleDateString('en-GB', o)
export const fmtTime = (s: string) => toDate(s).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' })

export function relDay(d: Date) {
  const midnight = (x: Date) => new Date(x).setHours(0, 0, 0, 0)
  const days = Math.round((midnight(new Date()) - midnight(d)) / 864e5)
  if (days === 0) return 'Today'
  if (days === 1) return 'Yesterday'
  return d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' })
}

export function ageFrom(dob?: string | null) {
  if (!dob) return null
  const [now, b] = [new Date(), new Date(dob)]
  const hadBirthday = now.getMonth() > b.getMonth() || (now.getMonth() === b.getMonth() && now.getDate() >= b.getDate())
  return now.getFullYear() - b.getFullYear() - (hadBirthday ? 0 : 1)
}
export const ageText = (a: number) => (a < 0.25 ? 'under 3 months old' : a < 0.5 ? '3 to 6 months old' : a < 1 ? '6 to 12 months old' : `aged ${Math.floor(a)}`)

/** Mirrors the server's password rules. */
export const PW_RULES: [string, (v: string) => boolean][] = [
  ['8 to 72 characters', (v) => v.length >= 8 && v.length <= 72],
  ['An uppercase letter', (v) => /[A-Z]/.test(v)],
  ['A number', (v) => /\d/.test(v)],
  ['A symbol', (v) => /[!@#$%^&*()\-_=+[\]{}|;:,.<>?]/.test(v)],
]
export const pwOk = (v: string) => PW_RULES.every(([, ok]) => ok(v))
