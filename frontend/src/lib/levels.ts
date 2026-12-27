import type { IconName } from './icons.ts'

export type Level = 'self_care' | 'pharmacy' | 'gp' | 'urgent' | 'emergency'
export type Kind = 'ae' | 'hosp' | 'pharm' | 'gp'

export const LEVELS: Record<Level, { rank: number; label: string; short: string; icon: IconName; kind?: Kind; find?: string }> = {
  self_care: { rank: 0, label: 'Look after yourself at home', short: 'Home', icon: 'home' },
  pharmacy: { rank: 1, label: 'Ask a pharmacist', short: 'Pharmacist', icon: 'pill', kind: 'pharm', find: 'Find a pharmacy' },
  gp: { rank: 2, label: 'Contact your GP', short: 'GP', icon: 'steth', kind: 'gp', find: 'Find a GP surgery' },
  urgent: { rank: 3, label: 'Get help today', short: 'Today', icon: 'clock', kind: 'ae', find: 'Find urgent care' },
  emergency: { rank: 4, label: 'Call 999 or go to A&E', short: '999', icon: 'siren', kind: 'ae', find: 'Find the nearest A&E' },
}
export const ORDER = Object.keys(LEVELS) as Level[]

export const DURATIONS = { today: 'Today', '1_3_days': '1 to 3 days', '4_7_days': '4 to 7 days', '1_3_weeks': '1 to 3 weeks', over_3_weeks: 'More than 3 weeks' }
export const SEVERITIES = { mild: 'Mild', moderate: 'Moderate', severe: 'Severe' }

/** Severity 1 to 10 as a colour band. */
export const band = (v: number) => (v <= 3 ? 'low' : v <= 6 ? 'mid' : 'high')
