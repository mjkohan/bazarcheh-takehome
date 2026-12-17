import { buildAttentionList, countOverdue } from './attention';
import { CALENDAR, teh } from './test-calendar';
import { makeMessage } from './test-utils';

const iso = (ms: number) => new Date(ms).toISOString();
const NOW = teh(2026, 10, 26, 14, 0); // Monday 14:00 Tehran

describe('needs-attention list', () => {
  const high = (id: string, receivedMs: number, extra = {}) =>
    makeMessage({ message_id: id, high_severity: true, received_at: iso(receivedMs), ...extra });

  it('keeps only unanswered, high-severity, non-resend messages already received', () => {
    const rows = buildAttentionList(
      [
        high('KEEP', teh(2026, 10, 26, 13)),
        makeMessage({ message_id: 'LOW', received_at: iso(teh(2026, 10, 26, 9)) }),
        high('RESEND', teh(2026, 10, 26, 9), { duplicate_of: 'KEEP' }),
        high('ANSWERED', teh(2026, 10, 26, 9), { answered_at: iso(teh(2026, 10, 26, 13)) }),
        high('ANSWER_LATER', teh(2026, 10, 26, 9), { answered_at: iso(teh(2026, 10, 26, 15)) }),
        high('FUTURE', teh(2026, 10, 26, 15)),
        high('NO_TIME', 0, { received_at: null }),
      ],
      NOW,
      CALENDAR,
      2,
    );
    expect(rows.map((r) => r.message.message_id).sort()).toEqual(['ANSWER_LATER', 'KEEP']);
  });

  it('sorts most overdue first, then closest to breaking the promise', () => {
    const rows = buildAttentionList(
      [
        high('FRESH', teh(2026, 10, 26, 13, 50)), // 110 left
        high('LATE', teh(2026, 10, 26, 9)), // -180
        high('SOON', teh(2026, 10, 26, 12, 30)), // 30 left
        high('EXACT', teh(2026, 10, 26, 12)), // 0 -> overdue
        high('LATER', teh(2026, 10, 26, 10)), // -120
      ],
      NOW,
      CALENDAR,
      2,
    );
    expect(rows.map((r) => [r.message.message_id, r.minutesLeft])).toEqual([
      ['LATE', -180],
      ['LATER', -120],
      ['EXACT', 0],
      ['SOON', 30],
      ['FRESH', 110],
    ]);
    expect(countOverdue(rows)).toBe(3);
  });
});
