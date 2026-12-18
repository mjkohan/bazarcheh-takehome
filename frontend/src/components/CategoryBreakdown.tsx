import { CATEGORIES, type Category } from '../types';
import { formatCategory, formatNumber, formatPercent } from '../format';

interface Props {
  counts: Partial<Record<Category, number>>;
  total: number;
}

/** What customers struggle with: unique messages per category, largest first. */
export default function CategoryBreakdown({ counts, total }: Props) {
  const rows = CATEGORIES.map((cat) => ({ cat, count: counts[cat] ?? 0 })).sort(
    (a, b) => b.count - a.count,
  );
  return (
    <section className="card" aria-labelledby="categories-title">
      <div className="card-head">
        <h2 id="categories-title">مشتریان با چه چیزی مشکل دارند؟</h2>
      </div>
      <p className="card-sub">سهم هر دسته از پیام‌های یکتا (بدون تکراری‌ها).</p>
      <ul className="breakdown">
        {rows.map(({ cat, count }) => {
          const width = total ? (count / total) * 100 : 0;
          return (
            <li key={cat}>
              <span className="cat-name">{formatCategory(cat)}</span>
              <span className="cat-nums">
                <span className="cat-count">{formatNumber(count)}</span>
                <span className="cat-pct">{formatPercent(count, total)}</span>
              </span>
              <span className="bar" aria-hidden="true">
                <span className="bar-fill" style={{ width: `${width}%` }} />
              </span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
