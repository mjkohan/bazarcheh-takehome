import { businessMinutesBetween, businessMinutesLeft } from './sla';
import { CALENDAR, teh } from './test-calendar';

// Same cases as backend/tests/test_sla.py
describe('business calendar', () => {
  it('counts in Tehran time, not UTC', () => {
    // 05:00-06:30 UTC Monday = 08:30-10:00 Tehran -> 60 minutes
    expect(businessMinutesBetween(Date.UTC(2026, 9, 26, 5), Date.UTC(2026, 9, 26, 6, 30), CALENDAR)).toBe(60);
  });
  it('skips nights', () => {
    expect(businessMinutesBetween(teh(2026, 10, 26, 16, 30), teh(2026, 10, 27, 9, 30), CALENDAR)).toBe(60);
  });
  it('skips Thursday and Friday', () => {
    expect(businessMinutesBetween(teh(2026, 10, 28, 16), teh(2026, 10, 31, 10), CALENDAR)).toBe(120);
  });
  it('skips official holidays', () => {
    // Tuesday 2026-04-14 is 1405/01/25
    expect(businessMinutesBetween(teh(2026, 4, 13, 16, 30), teh(2026, 4, 15, 9, 30), CALENDAR)).toBe(60);
  });
  it('starts the clock at the next opening for out-of-hours messages', () => {
    expect(businessMinutesBetween(teh(2026, 10, 29, 20), teh(2026, 10, 31, 10), CALENDAR)).toBe(60);
  });
  it('is zero for empty or reversed intervals', () => {
    expect(businessMinutesBetween(teh(2026, 10, 26, 10), teh(2026, 10, 26, 10), CALENDAR)).toBe(0);
    expect(businessMinutesBetween(teh(2026, 10, 26, 12), teh(2026, 10, 26, 10), CALENDAR)).toBe(0);
  });

  it.each([
    [teh(2026, 10, 26, 10, 0), 120],
    [teh(2026, 10, 26, 11, 59, 30), 1],
    [teh(2026, 10, 26, 12, 0), 0],
    [teh(2026, 10, 26, 12, 0, 30), 0],
    [teh(2026, 10, 26, 13, 15), -75],
    [teh(2026, 10, 27, 9, 30), -330],
  ])('minutes left at %s is %s', (now, expected) => {
    const left = businessMinutesLeft(teh(2026, 10, 26, 10), now, 2, CALENDAR);
    expect(left).toBe(expected);
    expect(Object.is(left, -0)).toBe(false);
  });
});
