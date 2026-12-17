import { businessMinutesLeft } from './sla';
import type { BusinessCalendar, Message } from './types';

export interface AttentionRow {
  message: Message;
  /** Business minutes until the 2-hour promise breaks; <= 0 = overdue. */
  minutesLeft: number;
}

function time(iso: string | null): number | null {
  if (!iso) return null;
  const t = Date.parse(iso);
  return Number.isNaN(t) ? null : t;
}

/**
 * Every high-severity message that is not a resend and is unanswered at `nowMs`,
 * most overdue first, then closest to breaking the promise.
 */
export function buildAttentionList(
  messages: Message[],
  nowMs: number,
  cal: BusinessCalendar,
  slaHours: number,
): AttentionRow[] {
  const rows: AttentionRow[] = [];
  for (const message of messages) {
    if (message.duplicate_of || !message.high_severity) continue;
    const received = time(message.received_at);
    if (received === null || received > nowMs) continue;
    const answered = time(message.answered_at);
    if (answered !== null && answered <= nowMs) continue;
    rows.push({ message, minutesLeft: businessMinutesLeft(received, nowMs, slaHours, cal) });
  }
  return rows.sort(
    (a, b) =>
      a.minutesLeft - b.minutesLeft ||
      (time(a.message.received_at) ?? 0) - (time(b.message.received_at) ?? 0) ||
      a.message.message_id.localeCompare(b.message.message_id),
  );
}

export function countOverdue(rows: AttentionRow[]): number {
  return rows.filter((r) => r.minutesLeft <= 0).length;
}
