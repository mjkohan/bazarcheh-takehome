import { useMemo, useState, type ReactNode } from 'react';
import { CATEGORIES, type Message } from '../types';
import { formatCategory, formatChannel, formatDate, formatNumber } from '../format';

const MAX_ROWS = 200;
const ORDER_REF = /(BZ\s*-?\s*[0-9۰-۹٠-٩]+)/gi;

/** Highlight order ids as React elements. Customer text is never parsed as HTML. */
export function highlightOrders(text: string): ReactNode[] {
  return text.split(ORDER_REF).map((part, i) =>
    i % 2 === 1 ? (
      <mark key={i} className="order-ref">
        {part}
      </mark>
    ) : (
      part
    ),
  );
}

export default function MessagesTable({ messages }: { messages: Message[] }) {
  const [category, setCategory] = useState('');
  const [query, setQuery] = useState('');
  const [showResends, setShowResends] = useState(false);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return messages.filter(
      (m) =>
        (showResends || !m.duplicate_of) &&
        (!category || m.category === category) &&
        (!q ||
          `${m.message_id} ${m.customer_id} ${m.order_ref ?? ''} ${m.subject} ${m.body}`
            .toLowerCase()
            .includes(q)),
    );
  }, [messages, category, query, showResends]);
  const rows = filtered.slice(0, MAX_ROWS);

  return (
    <section className="card" aria-labelledby="messages-title">
      <div className="card-head">
        <h2 id="messages-title">همهٔ پیام‌ها</h2>
      </div>
      <div className="filters">
        <input
          type="search"
          placeholder="جستجو (متن، شمارهٔ سفارش، شناسه)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          aria-label="جستجو"
        />
        <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="دسته">
          <option value="">همهٔ دسته‌ها</option>
          {CATEGORIES.map((c) => (
            <option key={c} value={c}>
              {formatCategory(c)}
            </option>
          ))}
        </select>
        <label>
          <input type="checkbox" checked={showResends} onChange={(e) => setShowResends(e.target.checked)} />{' '}
          نمایش پیام‌های تکراری
        </label>
      </div>
      <p className="table-meta">
        نمایش {formatNumber(rows.length)} از {formatNumber(filtered.length)} پیام
        {filtered.length > MAX_ROWS && ' (برای دیدن بقیه، جستجو یا فیلتر کنید)'}
      </p>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>شناسه</th>
              <th>دسته</th>
              <th>شدت بالا</th>
              <th>سفارش</th>
              <th>کانال</th>
              <th>دریافت</th>
              <th>پاسخ</th>
              <th>موضوع</th>
              <th>متن</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((m) => (
              <tr key={m.message_id} className={m.duplicate_of ? 'duplicate' : undefined}>
                <td className="mono nowrap">
                  {m.message_id}
                  {m.duplicate_of && (
                    <div className="muted dup-of">
                      تکرارِ <span className="mono">{m.duplicate_of}</span>
                    </div>
                  )}
                </td>
                <td className="nowrap">{formatCategory(m.category)}</td>
                <td>{m.high_severity && <span className="pill danger">بله</span>}</td>
                <td className="mono nowrap">{m.order_ref ?? '-'}</td>
                <td className="nowrap">{formatChannel(m.channel)}</td>
                <td className="nowrap">{formatDate(m.received_at)}</td>
                <td className="nowrap">
                  {m.answered_at ? formatDate(m.answered_at) : <span className="pill muted">بی‌پاسخ</span>}
                </td>
                <td dir="auto">{m.subject}</td>
                <td dir="auto" className="body-cell">
                  {highlightOrders(m.body)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
