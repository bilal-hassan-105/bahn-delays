import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { Prediction } from '../api'
import { WEEKDAYS, percent } from '../outcomes'

const asPercent = (value: unknown) => percent(Number(value))
const MIN_RUNS = 10 // fewer arrivals say more about luck than the train

export function HistoryCharts({ history }: { history: Prediction['history'] }) {
  const months = history.by_month.filter((m) => m.runs >= MIN_RUNS)
  const weekdays = history.by_weekday
    .filter((d) => d.runs >= MIN_RUNS)
    .map((d) => ({ ...d, day: WEEKDAYS[d.weekday - 1] }))
  if (months.length === 0 && weekdays.length === 0) return null

  return (
    <section className="card">
      <h2>History at this station</h2>
      <p className="muted">Months and weekdays with at least {MIN_RUNS} arrivals.</p>
      <div className="charts">
        <figure>
          <figcaption>On time, by month</figcaption>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={months}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="month" fontSize={12} />
              <YAxis domain={[0, 1]} tickFormatter={asPercent} fontSize={12} width={44} />
              <Tooltip formatter={asPercent} />
              <Line
                type="linear"
                dataKey="on_time_rate"
                name="On time"
                stroke="var(--accent)"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </figure>
        <figure>
          <figcaption>On time, by weekday</figcaption>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={weekdays}>
              <CartesianGrid strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="day" fontSize={12} />
              <YAxis domain={[0, 1]} tickFormatter={asPercent} fontSize={12} width={44} />
              <Tooltip formatter={asPercent} />
              <Bar dataKey="on_time_rate" name="On time" fill="var(--accent)" radius={4} />
            </BarChart>
          </ResponsiveContainer>
        </figure>
      </div>
    </section>
  )
}
