import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import App from './App';
import { CALENDAR, teh } from './test-calendar';
import { makeMessage } from './test-utils';
import type { AnalyzeResult } from './types';

const iso = (ms: number) => new Date(ms).toISOString();

function result(): AnalyzeResult {
  const messages = [
    makeMessage({ message_id: 'SOON', high_severity: true, received_at: iso(teh(2026, 10, 26, 12, 30)) }),
    makeMessage({ message_id: 'LATE', high_severity: true, received_at: iso(teh(2026, 10, 26, 9)) }),
    makeMessage({ message_id: 'CALM', received_at: iso(teh(2026, 10, 26, 9)) }),
    makeMessage({ message_id: 'DUP', high_severity: true, duplicate_of: 'LATE', received_at: iso(teh(2026, 10, 26, 10)) }),
  ];
  return {
    total_unique_messages: 3,
    category_counts: { delivery: 3, payment: 0, refund: 0, product_quality: 0, account: 0, other: 0 },
    urgent_message_ids: [],
    messages,
    now: iso(teh(2026, 10, 26, 8)),
    sla_business_hours: 2,
    calendar: CALENDAR,
    warnings: [],
    llm_usage: null,
  };
}

describe('App', () => {
  let fetchMock: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    // Freeze the browser clock like the QA smoke tests do; keep setTimeout real for waitFor.
    vi.useFakeTimers({ toFake: ['Date', 'setInterval', 'clearInterval'] });
    vi.setSystemTime(teh(2026, 10, 26, 14, 0));
    fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify(result()), { status: 200 }));
    vi.stubGlobal('fetch', fetchMock);
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  async function upload() {
    render(<App />);
    const file = new File(['message_id\n'], 'export.csv', { type: 'text/csv' });
    fireEvent.change(screen.getByTestId('upload-input'), { target: { files: [file] } });
    fireEvent.click(screen.getByTestId('analyze-button'));
    await waitFor(() => expect(screen.getAllByTestId('attention-row')).toHaveLength(2));
  }

  const rowState = () =>
    screen.getAllByTestId('attention-row').map((r) => [r.dataset.messageId, r.dataset.businessMinutesLeft]);

  it('lists attention rows in order with business minutes, and the urgent count matches', async () => {
    await upload();
    expect(rowState()).toEqual([
      ['LATE', '-180'],
      ['SOON', '30'],
    ]);
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('۱');
  });

  it('keeps the countdown live without re-uploading or calling the server', async () => {
    await upload();
    expect(fetchMock).toHaveBeenCalledTimes(1);

    act(() => {
      vi.advanceTimersByTime(31 * 60_000); // 14:31 -> SOON breaches its promise
    });
    expect(rowState()).toEqual([
      ['LATE', '-211'],
      ['SOON', '-1'],
    ]);
    expect(screen.getByTestId('urgent-count')).toHaveTextContent('۲');

    act(() => {
      vi.advanceTimersByTime(3 * 60 * 60_000); // past 17:00: the business clock stops
    });
    expect(rowState()).toEqual([
      ['LATE', '-360'],
      ['SOON', '-150'],
    ]);
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('shows the server error', async () => {
    fetchMock.mockResolvedValueOnce(new Response(JSON.stringify({ detail: 'export is missing columns: body' }), { status: 400 }));
    render(<App />);
    fireEvent.change(screen.getByTestId('upload-input'), { target: { files: [new File(['x'], 'x.csv')] } });
    fireEvent.click(screen.getByTestId('analyze-button'));
    expect(await screen.findByRole('alert')).toHaveTextContent('missing columns');
  });
});
