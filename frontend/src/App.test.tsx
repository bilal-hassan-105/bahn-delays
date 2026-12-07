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

test('picking a train shows its prediction', async () => {
  render(<App />)

  await userEvent.click(await screen.findByRole('radio', { name: /IC 2231/ }))

  expect(await screen.findByText(/chance of arriving on time/)).toHaveTextContent('62%')
  const predictionCall = vi.mocked(fetch).mock.calls.at(-1)?.[0] as string
  expect(new URL(predictionCall, 'http://x').searchParams.get('train')).toBe('IC 2231')
})

test('changing the route clears the chosen train', async () => {
  render(<App />)
  await userEvent.click(await screen.findByRole('radio', { name: /IC 2231/ }))
  await screen.findByText(/chance of arriving on time/)

  await userEvent.click(screen.getByRole('button', { name: /swap/i }))

  expect(screen.queryByText(/chance of arriving on time/)).not.toBeInTheDocument()
})
