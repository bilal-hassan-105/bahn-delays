import type { Train } from '../api'

interface Props {
  trains: Train[]
  selected: string
  onSelect: (train: string) => void
}

export function TrainPicker({ trains, selected, onSelect }: Props) {
  if (trains.length === 0) {
    return <p className="muted">No direct trains between these stations on this day.</p>
  }

  return (
    <fieldset className="train-picker">
      <legend>Choose your train</legend>
      {trains.map((t) => (
        <label key={`${t.train}-${t.departs}`} className={t.train === selected ? 'selected' : ''}>
          <input
            type="radio"
            name="train"
            value={t.train}
            checked={t.train === selected}
            onChange={() => onSelect(t.train)}
          />
          <span className="time">
            {t.departs} → {t.arrives}
          </span>
          <span className="train-name">{t.train}</span>
        </label>
      ))}
    </fieldset>
  )
}
