import type { Train } from '../api'
import { percent } from '../outcomes'

interface Props {
  trains: Train[]
  selected: string
  suggested?: string
  onSelect: (train: string) => void
}

export function TrainPicker({ trains, selected, suggested, onSelect }: Props) {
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
          </span>
        </label>
      ))}
    </fieldset>
  )
}
