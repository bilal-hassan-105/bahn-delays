import { lazy, Suspense, useState } from 'react'
import { predictionUrl, stationsUrl, trainsUrl } from './api'
import type { Prediction, Train } from './api'
import { PredictionCard } from './components/PredictionCard'
import { RouteForm } from './components/RouteForm'
import type { Route } from './components/RouteForm'
import { TrainPicker } from './components/TrainPicker'
import { leavesBetween, suggestTrain } from './trains'
import { useApi } from './useApi'

// Charts are most of the bundle, so they load only once there is a prediction to show.
const HistoryCharts = lazy(() =>
  import('./components/HistoryCharts').then((m) => ({ default: m.HistoryCharts })),
)

function tomorrow(): string {
  const date = new Date()
  date.setDate(date.getDate() + 1)
  return date.toLocaleDateString('sv-SE') // YYYY-MM-DD in local time
}

export default function App() {
  const [route, setRoute] = useState<Route>({
    origin: 'Magdeburg Hbf',
    destination: 'Halle (Saale) Hbf',
    travelDate: tomorrow(),
    leaveAfter: '07:00',
    leaveBefore: '10:00',
  })
  const [train, setTrain] = useState('')
  const { origin, destination, travelDate, leaveAfter, leaveBefore } = route
  const routeChosen = Boolean(origin && destination && travelDate && origin !== destination)

  const stations = useApi<string[]>(stationsUrl)
  const trains = useApi<Train[]>(routeChosen ? trainsUrl(origin, destination, travelDate) : null)
  const inWindow = (trains.data ?? []).filter((t) => leavesBetween(t, leaveAfter, leaveBefore))
  const suggested = suggestTrain(inWindow)
  // Until the traveller picks a train in the window, predict the suggested one.
  const chosen = inWindow.some((t) => t.train === train) ? train : (suggested?.train ?? '')
  const prediction = useApi<Prediction>(
    routeChosen && chosen ? predictionUrl(origin, destination, chosen, travelDate) : null,
  )

  const changeRoute = (next: Route) => {
    setRoute(next)
    setTrain('')
  }

  return (
    <main>
      <header>
        <h1>Will my train be late?</h1>
        <p className="muted">
          Delay predictions for Deutsche Bahn trains, learned from 2+ years of arrivals.
        </p>
      </header>

      <section className="card">
        {stations.error && <p className="error">{stations.error}</p>}
        <RouteForm stations={stations.data ?? []} route={route} onChange={changeRoute} />
        {trains.loading && <p className="muted">Loading trains…</p>}
        {trains.error && <p className="error">{trains.error}</p>}
        {trains.data && (
          <TrainPicker
            origin={origin}
            destination={destination}
            trains={inWindow}
            selected={chosen}
            suggested={suggested?.train}
            onSelect={setTrain}
          />
        )}
      </section>

      {prediction.loading && <p className="muted">Predicting…</p>}
      {prediction.error && <p className="error">{prediction.error}</p>}
      {prediction.data && (
        <>
          <PredictionCard prediction={prediction.data} />
          <Suspense fallback={<p className="muted">Loading charts…</p>}>
            <HistoryCharts history={prediction.data.history} />
          </Suspense>
        </>
      )}

      <footer className="muted">
        Data:{' '}
        <a href="https://huggingface.co/datasets/piebro/deutsche-bahn-data">
          piebro/deutsche-bahn-data
        </a>{' '}
        (CC BY 4.0). Not affiliated with Deutsche Bahn.
      </footer>
    </main>
  )
}
