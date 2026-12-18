import { useMemo, useState } from 'react';
import { analyze } from './api';
import { buildAttentionList, countOverdue } from './attention';
import AttentionList, { SOON_MINUTES } from './components/AttentionList';
import CategoryBreakdown from './components/CategoryBreakdown';
import MessagesTable from './components/MessagesTable';
import SummaryTiles from './components/SummaryTiles';
import UploadForm from './components/UploadForm';
import { formatDate, formatNumber } from './format';
import type { AnalyzeResult } from './types';
import { useNow } from './useNow';

export default function App() {
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const now = useNow(30_000);

  async function handleSubmit(file: File) {
    setLoading(true);
    setError(null);
    try {
      setResult(await analyze(file));
    } catch (e) {
      setResult(null);
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  }

  // Recomputed from the browser clock on every tick: no server or LLM calls.
  const attention = useMemo(
    () => (result ? buildAttentionList(result.messages, now, result.calendar, result.sla_business_hours) : []),
    [result, now],
  );
  const overdue = countOverdue(attention);
  const soon = attention.filter((r) => r.minutesLeft > 0 && r.minutesLeft <= SOON_MINUTES).length;
  const resends = result ? result.messages.length - result.total_unique_messages : 0;

  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              ب
            </span>
            <div>
              <h1>داشبورد پشتیبانی بازارچه</h1>
              <p className="muted small">پیام‌های فوری، مشکلات مشتریان و آمار قابل اعتماد</p>
            </div>
          </div>
          {result && (
            <span className="live" title="به‌روزرسانی خودکار هر ۳۰ ثانیه">
              <span className="live-dot" aria-hidden="true" />
              اکنون: {formatDate(new Date(now).toISOString())}
            </span>
          )}
        </div>
      </header>
      <main className="container stack">
        <UploadForm onSubmit={handleSubmit} loading={loading} hero={!result} />
        {error && (
          <p className="notice danger" role="alert">
            {error}
          </p>
        )}
        {result && (
          <>
            <p className="statusline">
              <span>{formatNumber(result.messages.length)} پیام در فایل</span>
              <span className="sep">•</span>
              <span>{formatNumber(resends)} پیام تکراری حذف شد</span>
              <span className="sep">•</span>
              <span>به‌روزرسانی خودکار هر ۳۰ ثانیه، بدون بارگذاری دوباره</span>
            </p>
            {result.warnings.map((w) => (
              <p key={w} className="notice warn" dir="auto">
                {w}
              </p>
            ))}
            <SummaryTiles
              total={result.total_unique_messages}
              urgent={overdue}
              attention={attention.length}
              soon={soon}
            />
            <div className="grid-main">
              <AttentionList rows={attention} />
              <aside>
                <CategoryBreakdown counts={result.category_counts} total={result.total_unique_messages} />
              </aside>
            </div>
            <MessagesTable messages={result.messages} />
          </>
        )}
      </main>
    </>
  );
}
