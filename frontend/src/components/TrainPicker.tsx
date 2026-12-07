import type { Train } from '../api'
import { percent } from '../outcomes'

interface Props {
  origin: string
  destination: string
  trains: Train[]
  selected: string
  suggested?: string
  onSelect: (train: string) => void
}

export function TrainPicker({ origin, destination, trains, selected, suggested, onSelect }: Props) {
  if (trains.length === 0) {
    return <p className="muted">No direct trains in this time window on this day.</p>
  }

  return (
    <fieldset className="train-picker">
      <legend>Choose your train</legend>
      {suggested && (
        <p className="muted hint">Suggested: the train most often on time in this window.</p>
      )}
      {trains.map((t) => (
        <label key={`${t.train}-${t.departs}`} className={t.train === selected ? 'selected' : ''}>
          <input
            type="radio"
            name="train"
            value={t.train}
            checked={t.train === selected}
            onChange={() => onSelect(t.train)}
          />
          <span className="train-info">
            <span>
              <span className="time">
                {t.departs} → {t.arrives}
              </span>
              {t.train === suggested && <span className="badge">Suggested</span>}
            </span>
            <span className="train-name">
              {t.train}
              {t.on_time_rate !== null && ` · ${percent(t.on_time_rate)} on time`}
            </span>
            {t.from_station !== origin && <span className="other-station">from {t.from_station}</span>}
            {t.to_station !== destination && <span className="other-station">to {t.to_station}</span>}
          </span>
        </label>
      ))}
    </fieldset>
  )
}
