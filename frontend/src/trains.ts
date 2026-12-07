import type { Train } from './api'
import { MIN_RUNS } from './outcomes'

/** Times are "HH:MM"; a window like 22:00–02:00 runs past midnight. */
export function leavesBetween(train: Train, from: string, to: string): boolean {
  const { departs } = train
  return from <= to ? departs >= from && departs <= to : departs >= from || departs <= to
}

/** The train most often on time, among those with enough history; the earlier one on a tie. */
export function suggestTrain(trains: Train[]): Train | undefined {
  let best: Train | undefined
  for (const t of trains) {
    if (t.runs < MIN_RUNS || t.on_time_rate === null) continue
    if (!best || t.on_time_rate > (best.on_time_rate ?? 0)) best = t
  }
  return best
}
