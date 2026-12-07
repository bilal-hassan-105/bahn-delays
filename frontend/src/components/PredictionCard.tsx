import type { Prediction } from '../api'
import { OUTCOMES, percent } from '../outcomes'

export function PredictionCard({ prediction }: { prediction: Prediction }) {
  const { probabilities } = prediction
  const date = new Date(`${prediction.travel_date}T00:00`).toLocaleDateString('en-GB', {
    weekday: 'short',
    day: 'numeric',
    month: 'short',
  })

  return (
    <section className="card" aria-labelledby="prediction-heading">
      <p className="muted">
        {prediction.train} · {date} · {prediction.departs} {prediction.origin} →{' '}
        {prediction.arrives} {prediction.destination}
      </p>
      <h2 id="prediction-heading">
        <span className="big">{percent(probabilities.on_time)}</span> chance of arriving on time
      </h2>

      <div className="outcome-bar" aria-hidden="true">
        {OUTCOMES.map(({ key }) => (
          <span key={key} className={`outcome-${key}`} style={{ flexGrow: probabilities[key] }} />
        ))}
      </div>
      <ul className="legend">
        {OUTCOMES.map(({ key, label }) => (
          <li key={key}>
            <span className={`swatch outcome-${key}`} />
            {label} <strong>{percent(probabilities[key])}</strong>
          </li>
        ))}
      </ul>

      <h3>Why</h3>
      <ul className="explanation">
        {prediction.explanation.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
    </section>
  )
}
