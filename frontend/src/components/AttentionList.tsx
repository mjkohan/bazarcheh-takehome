import { useState } from 'react';
import type { AttentionRow } from '../attention';
import { requestDraft } from '../api';
import {
  describeMinutesLeft,
  formatCategory,
  formatChannel,
  formatDate,
  formatNumber,
} from '../format';
import type { Message } from '../types';

/** Rows this close to the promise (business minutes) are flagged as "soon". */
export const SOON_MINUTES = 30;

interface Props {
  rows: AttentionRow[];
}

function badgeClass(minutesLeft: number): string {
  if (minutesLeft <= 0) return 'badge overdue';
  if (minutesLeft <= SOON_MINUTES) return 'badge soon';
  return 'badge ok';
}

export default function AttentionList({ rows }: Props) {
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState<string | null>(null);

  async function onDraft(m: Message) {
    setBusy(m.message_id);
    try {
      const d = await requestDraft({
        message_id: m.message_id,
        customer_id: m.customer_id,
        subject: m.subject,
        body: m.body,
      });
      setDrafts((prev) => ({ ...prev, [m.message_id]: d.draft }));
    } finally {
      setBusy(null);
    }
  }

  return (
    <section className="card" aria-labelledby="attention-title">
      <h2 id="attention-title">نیازمند توجه ({formatNumber(rows.length)})</h2>
      <p className="muted">
        پیام‌های با شدت بالا که هنوز پاسخ نگرفته‌اند. زمان به ساعت کاری (شنبه تا چهارشنبه، ۹ تا ۱۷ تهران، بدون
        تعطیلات) تا شکستن قول ۲ ساعته شمرده می‌شود.
      </p>
      {rows.length === 0 ? (
        <p className="muted">فعلاً موردی نیست.</p>
      ) : (
        <ul className="attention-list">
          {rows.map(({ message: m, minutesLeft }) => (
            <li
              key={m.message_id}
              className="attention-row"
              data-testid="attention-row"
              data-message-id={m.message_id}
              data-business-minutes-left={minutesLeft}
            >
              <div className="attention-head">
                <span className={badgeClass(minutesLeft)}>{describeMinutesLeft(minutesLeft)}</span>
                <span className="attention-subject" dir="auto">
                  {m.subject || '(بدون موضوع)'}
                </span>
              </div>
              <p className="attention-body" dir="auto">
                {m.body}
              </p>
              <div className="attention-meta">
                <span>{formatCategory(m.category)}</span>
                {m.order_ref && <span className="mono">{m.order_ref}</span>}
                <span>{formatChannel(m.channel)}</span>
                <span>دریافت: {formatDate(m.received_at)}</span>
                <span className="mono">{m.message_id}</span>
              </div>
              <div className="attention-actions">
                <button
                  type="button"
                  data-testid="draft-button"
                  disabled={busy === m.message_id}
                  onClick={() => onDraft(m)}
                >
                  {busy === m.message_id ? 'در حال نوشتن…' : 'پیش‌نویس پاسخ (Draft reply)'}
                </button>
              </div>
              {drafts[m.message_id] !== undefined && (
                <div className="draft-panel" dir="auto" data-testid="draft-text">
                  {drafts[m.message_id]}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
