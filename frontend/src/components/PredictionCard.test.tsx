import { render, screen } from '@testing-library/react'
import { expect, test } from 'vitest'
import { PREDICTION } from '../test/fixtures'
import { PredictionCard } from './PredictionCard'

test('shows the on-time chance, every outcome and the reasons', () => {
  render(<PredictionCard prediction={PREDICTION} />)

  expect(screen.getByRole('heading', { level: 2 })).toHaveTextContent(
    '62% chance of arriving on time',
  )
  expect(screen.getByText('30+ min late')).toHaveTextContent('5%')
  expect(screen.getByText(PREDICTION.explanation[0])).toBeInTheDocument()
})
