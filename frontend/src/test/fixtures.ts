import type { Prediction, Train } from '../api'

export const STATIONS = ['Berlin Hauptbahnhof', 'Magdeburg Hbf']

export const TRAINS: Train[] = [
  { train: 'IC 2231', departs: '07:04', arrives: '08:28', on_time_rate: 0.7, runs: 400 },
  { train: 'RE 73720', departs: '07:12', arrives: '08:59', on_time_rate: 0.81, runs: 200 },
  { train: 'ICE 99', departs: '07:30', arrives: '08:40', on_time_rate: 1, runs: 3 },
  { train: 'ICE 555', departs: '11:00', arrives: '12:10', on_time_rate: 0.9, runs: 300 },
]

export const PREDICTION: Prediction = {
  train: 'IC 2231',
  departs: '07:04',
  arrives: '08:28',
  on_time_rate: 0.7,
  runs: 400,
  origin: 'Magdeburg Hbf',
  destination: 'Berlin Hauptbahnhof',
  travel_date: '2026-12-11',
  probabilities: {
    on_time: 0.62,
    late_6_15: 0.2,
    late_16_30: 0.1,
    late_30_plus: 0.05,
    canceled: 0.03,
  },
  history: {
    runs: 400,
    outcome_rates: { on_time: 0.7, late_6_15: 0.15, late_16_30: 0.08, late_30_plus: 0.04, canceled: 0.03 },
    by_weekday: [{ weekday: 5, on_time_rate: 0.6, runs: 60 }],
    by_month: [{ month: '2026-11', on_time_rate: 0.68, avg_delay_min: 4.2, runs: 30 }],
  },
  explanation: ['On time in 70% of 400 arrivals here since records began.'],
}
