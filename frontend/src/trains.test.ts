import { expect, test } from 'vitest'
import { TRAINS } from './test/fixtures'
import { leavesBetween, suggestTrain } from './trains'

const at = (departs: string) => ({ ...TRAINS[0], departs })

test('a window includes its edges', () => {
  expect(leavesBetween(at('07:00'), '07:00', '10:00')).toBe(true)
  expect(leavesBetween(at('10:00'), '07:00', '10:00')).toBe(true)
  expect(leavesBetween(at('10:01'), '07:00', '10:00')).toBe(false)
})

test('a window can run past midnight', () => {
  expect(leavesBetween(at('23:30'), '22:00', '02:00')).toBe(true)
  expect(leavesBetween(at('01:15'), '22:00', '02:00')).toBe(true)
  expect(leavesBetween(at('12:00'), '22:00', '02:00')).toBe(false)
})

test('suggests the most punctual train, ignoring thin history', () => {
  expect(suggestTrain(TRAINS.slice(0, 3))?.train).toBe('RE 73720')
})

test('suggests nothing without enough history', () => {
  expect(suggestTrain([TRAINS[2]])).toBeUndefined()
})
