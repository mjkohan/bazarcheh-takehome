import { act, fireEvent, render, screen, within } from '@testing-library/react';
import AttentionList from './components/AttentionList';
import type { AttentionRow } from './attention';
import { makeMessage } from './test-utils';
import type { Draft } from './types';

const ROW: AttentionRow = {
  message: makeMessage({
    message_id: 'M1a2b3c4d',
    customer_id: 'C123',
    subject: 'Charged twice',
    body: 'I was charged twice for order BZ-1.',
    high_severity: true,
  }),
  minutesLeft: -30,
};

function draftResponse(draft: Partial<Draft>): Response {
  const body: Draft = { message_id: 'M1a2b3c4d', draft: '', language: 'en', blocked: false, warnings: [], ...draft };
  return new Response(JSON.stringify(body), { status: 200 });
}

describe('draft reply flow', () => {
  let fetchMock: ReturnType<typeof vi.fn>;
  let writeText: ReturnType<typeof vi.fn>;

  beforeEach(() => {
    fetchMock = vi.fn();
    vi.stubGlobal('fetch', fetchMock);
    writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
  });

  afterEach(() => vi.unstubAllGlobals());

  it('asks for a draft only on click, then lets Sara edit and approve (copy)', async () => {
    fetchMock.mockResolvedValue(draftResponse({ draft: 'Hello, we are checking this. Bazarcheh Support' }));
    render(<AttentionList rows={[ROW]} />);
    expect(fetchMock).not.toHaveBeenCalled();

    const row = screen.getByTestId('attention-row');
    fireEvent.click(within(row).getByTestId('draft-button'));
    const box = (await within(row).findByTestId('draft-text')) as HTMLTextAreaElement;

    expect(fetchMock).toHaveBeenCalledTimes(1);
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/draft');
    expect(JSON.parse(init.body)).toEqual({
      message_id: 'M1a2b3c4d',
      customer_id: 'C123',
      subject: 'Charged twice',
      body: 'I was charged twice for order BZ-1.',
    });
    expect(box.value).toBe('Hello, we are checking this. Bazarcheh Support');
    expect(box).toHaveAttribute('dir', 'ltr');
    expect(screen.queryByTestId('draft-warning')).not.toBeInTheDocument();

    fireEvent.change(box, { target: { value: 'Hello Sara-edited text.' } });
    await act(async () => {
      fireEvent.click(within(row).getByTestId('draft-approve'));
    });
    expect(writeText).toHaveBeenCalledWith('Hello Sara-edited text.');
    expect(await screen.findByRole('status')).toHaveTextContent('کپی شد');
  });

  it('shows why when the draft is blocked, and never shows the unsafe text', async () => {
    fetchMock.mockResolvedValue(
      draftResponse({ blocked: true, draft: '', warnings: ['The draft mentions a currency or an amount.'] }),
    );
    render(<AttentionList rows={[ROW]} />);
    fireEvent.click(screen.getByTestId('draft-button'));

    const warning = await screen.findByTestId('draft-warning');
    expect(warning).toHaveTextContent('The draft mentions a currency or an amount.');
    expect((screen.getByTestId('draft-text') as HTMLTextAreaElement).value).toBe('');
    expect(screen.getByTestId('draft-approve')).toBeDisabled();
  });

  it('shows a warning when the request fails', async () => {
    fetchMock.mockRejectedValue(new TypeError('network down'));
    render(<AttentionList rows={[ROW]} />);
    fireEvent.click(screen.getByTestId('draft-button'));
    expect(await screen.findByTestId('draft-warning')).toBeInTheDocument();
  });

  it('keeps edits when the list re-renders on the next tick', async () => {
    fetchMock.mockResolvedValue(draftResponse({ draft: 'Original draft text' }));
    const { rerender } = render(<AttentionList rows={[ROW]} />);
    fireEvent.click(screen.getByTestId('draft-button'));
    const box = await screen.findByTestId('draft-text');
    fireEvent.change(box, { target: { value: 'my edit' } });

    rerender(<AttentionList rows={[{ ...ROW, minutesLeft: -31 }]} />);
    expect((screen.getByTestId('draft-text') as HTMLTextAreaElement).value).toBe('my edit');
  });
});
