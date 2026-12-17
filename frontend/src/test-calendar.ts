import type { BusinessCalendar } from './types';
import fixture from './calendar.fixture.json';

/**
 * The backend's calendar_payload(), checked into the repo. A backend test
 * (tests/test_sla.py) fails if the two drift apart.
 */
export const CALENDAR: BusinessCalendar = fixture;

/** Tehran wall-clock time as a UTC timestamp in ms. */
export function teh(y: number, mo: number, d: number, h = 0, mi = 0, s = 0): number {
  return Date.UTC(y, mo - 1, d, h, mi, s) - 210 * 60_000;
}
