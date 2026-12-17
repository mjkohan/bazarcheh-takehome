import { formatNumber } from '../format';

interface Props {
  total: number;
  urgent: number;
  attention: number;
  soon: number;
}

export default function SummaryTiles({ total, urgent, attention, soon }: Props) {
  return (
    <section className="tiles" aria-label="خلاصه">
      <div className="card tile urgent" data-testid="urgent-count">
        <div className="tile-label">فوری (مهلت ۲ ساعت کاری گذشته)</div>
        <div className="tile-value" data-testid="urgent">{formatNumber(urgent)}</div>
      </div>
      <div className="card tile soon">
        <div className="tile-label">نزدیک به مهلت</div>
        <div className="tile-value">{formatNumber(soon)}</div>
      </div>
      <div className="card tile">
        <div className="tile-label">نیازمند توجه</div>
        <div className="tile-value">{formatNumber(attention)}</div>
      </div>
      <div className="card tile">
        <div className="tile-label">پیام‌های یکتا</div>
        <div className="tile-value" data-testid="total">{formatNumber(total)}</div>
      </div>
    </section>
  );
}
