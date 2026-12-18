import type { ReactNode } from 'react';
import { formatNumber } from '../format';
import { AlertIcon, BellIcon, ClockIcon, InboxIcon } from './icons';

interface Props {
  total: number;
  urgent: number;
  attention: number;
  soon: number;
}

function Tile(props: { className?: string; label: string; icon: ReactNode; value: number; testId?: string; valueTestId?: string }) {
  return (
    <div className={`card tile ${props.className ?? ''}`} data-testid={props.testId}>
      <div className="tile-top">
        <span className="tile-label">{props.label}</span>
        <span className="tile-icon">{props.icon}</span>
      </div>
      <div className="tile-value" data-testid={props.valueTestId}>
        {formatNumber(props.value)}
      </div>
    </div>
  );
}

export default function SummaryTiles({ total, urgent, attention, soon }: Props) {
  return (
    <section className="tiles" aria-label="خلاصه">
      <Tile
        className="urgent"
        label="فوری (مهلت ۲ ساعت کاری گذشته)"
        icon={<AlertIcon />}
        value={urgent}
        testId="urgent-count"
        valueTestId="urgent"
      />
      <Tile className="soon" label="نزدیک به مهلت" icon={<ClockIcon />} value={soon} />
      <Tile className="attn" label="نیازمند توجه" icon={<BellIcon />} value={attention} />
      <Tile label="پیام‌های یکتا" icon={<InboxIcon />} value={total} valueTestId="total" />
    </section>
  );
}
