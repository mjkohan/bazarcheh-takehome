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
    <main className="container">
      <h1>داشبورد پشتیبانی بازارچه</h1>
      <p className="muted">فایل خروجی روزانهٔ پیام‌ها را بارگذاری کنید تا ببینید چه چیزی نیاز به توجه دارد.</p>
      <UploadForm onSubmit={handleSubmit} loading={loading} />
      {error && (
        <p className="notice danger" role="alert">
          {error}
        </p>
      )}
      {result && (
        <>
          <p className="muted">
            اکنون: {formatDate(new Date(now).toISOString())} (به‌روزرسانی خودکار هر ۳۰ ثانیه) ·{' '}
            {formatNumber(result.messages.length)} پیام در فایل، {formatNumber(resends)} پیام تکراری حذف شد.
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
          <AttentionList rows={attention} />
          <CategoryBreakdown counts={result.category_counts} total={result.total_unique_messages} />
          <MessagesTable messages={result.messages} />
        </>
      )}
    </main>
  );
}
