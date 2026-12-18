import { useState } from 'react';
import type { AttentionRow } from '../attention';
import { requestDraft } from '../api';
import { copyText } from '../clipboard';
import DraftPanel, { type DraftState } from './DraftPanel';
import { CheckIcon, SparkIcon } from './icons';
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

function status(minutesLeft: number): 'overdue' | 'soon' | 'ok' {
  if (minutesLeft <= 0) return 'overdue';
  if (minutesLeft <= SOON_MINUTES) return 'soon';
  return 'ok';
}

export default function AttentionList({ rows }: Props) {
  const [drafts, setDrafts] = useState<Record<string, DraftState>>({});

  const update = (id: string, next: DraftState) => setDrafts((prev) => ({ ...prev, [id]: next }));

  // Drafts are requested only here, on Sara's click: never in advance (LLM quota).
  async function onDraft(m: Message) {
    update(m.message_id, { status: 'loading' });
    try {
      const draft = await requestDraft({
        message_id: m.message_id,
        customer_id: m.customer_id,
        subject: m.subject,
        body: m.body,
      });
      update(m.message_id, { status: 'ready', draft, text: draft.blocked ? '' : draft.draft, copied: false });
    } catch {
      update(m.message_id, {
        status: 'failed',
        reason: 'ارتباط با سرور برقرار نشد.',
        text: '',
        copied: false,
      });
    }
  }

  function patch(id: string, change: { text?: string; copied: boolean }) {
    setDrafts((prev) => {
      const current = prev[id];
      if (!current || current.status === 'loading') return prev;
      return { ...prev, [id]: { ...current, ...change } };
    });
  }

  async function onApprove(id: string) {
    const current = drafts[id];
    if (!current || current.status === 'loading') return;
    patch(id, { copied: await copyText(current.text) });
  }

  return (
    <section className="card" aria-labelledby="attention-title">
      <div className="card-head">
        <h2 id="attention-title">
          نیازمند توجه <span className="count-pill">{formatNumber(rows.length)}</span>
        </h2>
      </div>
      <p className="card-sub">
        پیام‌های با شدت بالا که هنوز پاسخ نگرفته‌اند. زمان به ساعت کاری (شنبه تا چهارشنبه، ۹ تا ۱۷ تهران، بدون
        تعطیلات) تا شکستن قول ۲ ساعته شمرده می‌شود.
      </p>
      {rows.length === 0 ? (
        <div className="empty">
          <span className="empty-icon">
            <CheckIcon />
          </span>
          <strong>فعلاً موردی نیست.</strong>
          <span className="small">همهٔ پیام‌های مهم پاسخ گرفته‌اند.</span>
        </div>
      ) : (
        <ul className="attention-list">
          {rows.map(({ message: m, minutesLeft }) => {
            const state = status(minutesLeft);
            const draft = drafts[m.message_id];
            return (
              <li
                key={m.message_id}
                className={`attention-row is-${state}`}
                data-testid="attention-row"
                data-message-id={m.message_id}
                data-business-minutes-left={minutesLeft}
              >
                <div className="attention-head">
                  <span className={`badge ${state}`}>{describeMinutesLeft(minutesLeft)}</span>
                  <span className={`attention-subject${m.subject ? '' : ' none'}`} dir="auto">
                    {m.subject || '(بدون موضوع)'}
                  </span>
                </div>
                <p className="attention-body" dir="auto">
                  {m.body}
                </p>
                <div className="attention-foot">
                  <div className="attention-meta">
                    <span className="chip strong">{formatCategory(m.category)}</span>
                    {m.order_ref && <span className="chip mono">{m.order_ref}</span>}
                    <span className="chip">{formatChannel(m.channel)}</span>
                    <span className="chip">دریافت: {formatDate(m.received_at)}</span>
                    <span className="chip mono">{m.message_id}</span>
                  </div>
                  <button
                    type="button"
                    className="ghost"
                    data-testid="draft-button"
                    disabled={draft?.status === 'loading'}
                    onClick={() => onDraft(m)}
                  >
                    <SparkIcon />
                    {draft ? 'پیش‌نویس دوباره (Draft reply)' : 'پیش‌نویس پاسخ (Draft reply)'}
                  </button>
                </div>
                {draft && (
                  <DraftPanel
                    state={draft}
                    onChange={(text) => patch(m.message_id, { text, copied: false })}
                    onApprove={() => onApprove(m.message_id)}
                  />
                )}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
