import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from './App'
import { PREDICTION, STATIONS, TRAINS } from './test/fixtures'

const responses: Record<string, unknown> = {
  '/api/stations': STATIONS,
  '/api/trains': TRAINS,
  '/api/prediction': PREDICTION,
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => Response.json(responses[url.split('?')[0]])),
  )
})

afterEach(() => vi.unstubAllGlobals())

function lastPredictedTrain() {
  const urls = vi.mocked(fetch).mock.calls.map(([url]) => url as string)
  const last = urls.filter((url) => url.startsWith('/api/prediction')).at(-1)
  return last && new URL(last, 'http://x').searchParams.get('train')
}

test('suggests the most punctual train in the time window and predicts it', async () => {
  render(<App />)

  expect(await screen.findByRole('radio', { name: /Suggested.*RE 73720/ })).toBeChecked()
  expect(screen.queryByRole('radio', { name: /ICE 555/ })).not.toBeInTheDocument()
  expect(await screen.findByText(/chance of arriving on time/)).toBeInTheDocument()
  expect(lastPredictedTrain()).toBe('RE 73720')
})

test('says when a train ends at another station in the city', async () => {
  render(<App />)

  expect(await screen.findByRole('radio', { name: /RE 73720/ })).toHaveAccessibleName(/to Halle Nord/)
  expect(screen.getByRole('radio', { name: /IC 2231/ })).not.toHaveAccessibleName(/to Halle/)
})

test('picking another train predicts that one', async () => {
  render(<App />)

  await userEvent.click(await screen.findByRole('radio', { name: /IC 2231/ }))

  expect(await screen.findByText(/chance of arriving on time/)).toHaveTextContent('62%')
  expect(lastPredictedTrain()).toBe('IC 2231')
})
