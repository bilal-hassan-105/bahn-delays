import type { Outcome } from './api'

export const OUTCOMES: { key: Outcome; label: string }[] = [
  { key: 'on_time', label: 'On time' },
  { key: 'late_6_15', label: '6–15 min late' },
  { key: 'late_16_30', label: '16–30 min late' },
  { key: 'late_30_plus', label: '30+ min late' },
  { key: 'canceled', label: 'Canceled' },
]

export const MIN_RUNS = 10 // fewer arrivals say more about luck than the train

export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

export function percent(rate: number): string {
  return `${Math.round(rate * 100)}%`
}
