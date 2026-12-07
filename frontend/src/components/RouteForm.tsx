export interface Route {
  origin: string
  destination: string
  travelDate: string
  leaveAfter: string
  leaveBefore: string
}

interface Props {
  stations: string[]
  route: Route
  onChange: (route: Route) => void
}

export function RouteForm({ stations, route, onChange }: Props) {
  const update = (changes: Partial<Route>) => onChange({ ...route, ...changes })

  return (
    <form className="route-form" onSubmit={(event) => event.preventDefault()}>
      <label>
        From
        <StationSelect
          stations={stations}
          value={route.origin}
          onChange={(origin) => update({ origin })}
        />
      </label>
      <button
        type="button"
        className="swap"
        aria-label="Swap origin and destination"
        onClick={() => update({ origin: route.destination, destination: route.origin })}
      >
        ⇄
      </button>
      <label>
        To
        <StationSelect
          stations={stations}
          value={route.destination}
          onChange={(destination) => update({ destination })}
        />
      </label>
      <label>
        Date
        <input
          type="date"
          value={route.travelDate}
          onChange={(event) => update({ travelDate: event.target.value })}
          required
        />
      </label>
      <div className="time-window">
        <label>
          Leave after
          <input
            type="time"
            value={route.leaveAfter}
            onChange={(event) => update({ leaveAfter: event.target.value })}
            required
          />
        </label>
        <label>
          and before
          <input
            type="time"
            value={route.leaveBefore}
            onChange={(event) => update({ leaveBefore: event.target.value })}
            required
          />
        </label>
      </div>
    </form>
  )
}

function StationSelect(props: {
  stations: string[]
  value: string
  onChange: (station: string) => void
}) {
  return (
    <select value={props.value} onChange={(event) => props.onChange(event.target.value)}>
      <option value="">Choose a station</option>
      {props.stations.map((station) => (
        <option key={station}>{station}</option>
      ))}
    </select>
  )
}
