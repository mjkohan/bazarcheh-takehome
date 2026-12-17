import type { BusinessCalendar } from './types';

/*
 * Business-time arithmetic for the live countdown. Same rules as
 * backend/app/sla.py, driven by the calendar the backend sends, so the browser
 * can recompute "time left" every tick without calling the server or the LLM.
 */

const MINUTE = 60_000;
const DAY = 86_400_000;

interface Prepared {
  offset: number;
  open: number;
  close: number;
  workdays: Set<number>;
  holidays: Set<string>;
}

const prepared = new WeakMap<BusinessCalendar, Prepared>();

function hm(value: string): number {
  const [h, m] = value.split(':').map(Number);
  return (h * 60 + m) * MINUTE;
}

function prepare(cal: BusinessCalendar): Prepared {
  let p = prepared.get(cal);
  if (!p) {
    p = {
      offset: cal.utc_offset_minutes * MINUTE,
      open: hm(cal.open),
      close: hm(cal.close),
      workdays: new Set(cal.workdays),
      holidays: new Set(cal.holidays),
    };
    prepared.set(cal, p);
  }
  return p;
}

/** Business minutes in [startMs, endMs); 0 when end <= start. */
export function businessMinutesBetween(startMs: number, endMs: number, cal: BusinessCalendar): number {
  if (!(endMs > startMs)) return 0;
  const p = prepare(cal);
  // Shift to Tehran wall-clock time and do the arithmetic on UTC fields.
  const start = startMs + p.offset;
  const end = endMs + p.offset;
  let total = 0;
  for (let day = Math.floor(start / DAY) * DAY; day < end; day += DAY) {
    const date = new Date(day);
    if (!p.workdays.has(date.getUTCDay())) continue;
    if (p.holidays.has(date.toISOString().slice(0, 10))) continue;
    const lo = Math.max(day + p.open, start);
    const hi = Math.min(day + p.close, end);
    if (hi > lo) total += hi - lo;
  }
  return total / MINUTE;
}

/**
 * Whole business minutes until the promise breaks; <= 0 means breached.
 * Rounded up, so it reaches 0 exactly at the SLA ("exactly 2 hours counts").
 */
export function businessMinutesLeft(
  receivedMs: number,
  nowMs: number,
  slaHours: number,
  cal: BusinessCalendar,
): number {
  const left = slaHours * 60 - businessMinutesBetween(receivedMs, nowMs, cal);
  return Math.ceil(left - 1e-9) || 0; // `|| 0` turns -0 into 0
}
