export type Outcome = 'on_time' | 'late_6_15' | 'late_16_30' | 'late_30_plus' | 'canceled'

export interface Train {
  train: string
  from_station: string // may be another station in the chosen city
  to_station: string
  departs: string
  arrives: string
  on_time_rate: number | null // share of past arrivals at the destination
  runs: number // past arrivals at the destination
}

export interface WeekdayStat {
  weekday: number
  on_time_rate: number
  runs: number
}

export interface MonthStat {
  month: string
  on_time_rate: number
  avg_delay_min: number | null
  runs: number
}

export interface Prediction extends Train {
  origin: string
  destination: string
  travel_date: string
  probabilities: Record<Outcome, number>
  history: {
    runs: number
    outcome_rates: Record<Outcome, number>
    by_weekday: WeekdayStat[]
    by_month: MonthStat[]
  }
  explanation: string[]
}

export const stationsUrl = '/api/stations'

export function trainsUrl(origin: string, destination: string, travelDate: string): string {
  return `/api/trains?${new URLSearchParams({ origin, destination, travel_date: travelDate })}`
}

export function predictionUrl(
  origin: string,
  destination: string,
  train: string,
  travelDate: string,
): string {
  const params = new URLSearchParams({ origin, destination, train, travel_date: travelDate })
  return `/api/prediction?${params}`
}

export async function fetchJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(typeof body?.detail === 'string' ? body.detail : 'Something went wrong.')
  }
  return response.json() as Promise<T>
}
