import { render, screen, within } from '@testing-library/react';
import SummaryTiles from './components/SummaryTiles';
import CategoryBreakdown from './components/CategoryBreakdown';
import MessagesTable from './components/MessagesTable';
import { makeMessage } from './test-utils';

describe('SummaryTiles', () => {
  it('shows totals in the urgent-count hook', () => {
    render(<SummaryTiles total={1200} urgent={7} attention={9} soon={1} />);
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('۷');
  });
});

describe('CategoryBreakdown', () => {
  it('renders all six categories, largest first', () => {
    const counts = { delivery: 4, payment: 2, refund: 1, product_quality: 1, account: 1, other: 1 };
    render(<CategoryBreakdown counts={counts} total={10} />);
    const items = screen.getAllByRole('listitem');
    expect(items).toHaveLength(6);
    expect(items[0]).toHaveTextContent('ارسال و تحویل');
    expect(screen.getByText('۴۰.۰٪')).toBeInTheDocument();
  });

  it('survives missing categories and an empty export', () => {
    render(<CategoryBreakdown counts={{ delivery: 0 }} total={0} />);
    expect(screen.getAllByRole('listitem')).toHaveLength(6);
    expect(screen.queryByText(/NaN/)).not.toBeInTheDocument();
  });
});

describe('MessagesTable', () => {
  it('never renders customer text as HTML', () => {
    const body = 'my name shows as <img src=x onerror="window.__xss=1"> on BZ-12345';
    const { container } = render(<MessagesTable messages={[makeMessage({ body })]} />);
    expect(container.querySelector('img')).toBeNull();
    expect(screen.getByText('BZ-12345').tagName).toBe('MARK');
    expect((window as unknown as { __xss?: number }).__xss).toBeUndefined();
  });

  it('lets English text keep its own direction', () => {
    render(<MessagesTable messages={[makeMessage({ subject: 'Where is my order?' })]} />);
    expect(screen.getByText('Where is my order?')).toHaveAttribute('dir', 'auto');
  });

  it('hides resends unless asked', () => {
    const rows = [makeMessage(), makeMessage({ message_id: 'M2', duplicate_of: 'M1' })];
    render(<MessagesTable messages={rows} />);
    const table = screen.getByRole('table');
    expect(within(table).queryByText('M2')).not.toBeInTheDocument();
  });
});
