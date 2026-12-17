import { formatNumber } from '../format';

interface Props {
  total: number;
  urgent: number;
}

export default function SummaryTiles({ total, urgent }: Props) {
  return (
    <section className="tiles">
      <div className="card tile">
        <div className="tile-label">پیام‌های یکتا</div>
        <div className="tile-value" data-testid="total">{formatNumber(total)}</div>
      </div>
      <div className="card tile urgent" data-testid="urgent-count">
        <div className="tile-label">فوری (گذشته از مهلت ۲ ساعت کاری)</div>
        <div className="tile-value" data-testid="urgent">{formatNumber(urgent)}</div>
      </div>
    </section>
  );
}
