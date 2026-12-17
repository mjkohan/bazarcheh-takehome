import {
  describeMinutesLeft,
  formatCategory,
  formatDate,
  formatDuration,
  formatPercent,
  toFaDigits,
} from './format';

describe('format helpers', () => {
  it('uses Persian digits', () => {
    expect(toFaDigits('BZ-48219')).toBe('BZ-۴۸۲۱۹');
  });
  it('formats percentages, including an empty total', () => {
    expect(formatPercent(1, 4)).toBe('۲۵.۰٪');
    expect(formatPercent(0, 0)).toBe('۰.۰٪');
  });
  it('labels categories in Persian', () => {
    expect(formatCategory('product_quality')).toBe('کیفیت کالا');
    expect(formatCategory('unknown')).toBe('unknown');
  });
  it('shows Jalali dates in Tehran time', () => {
    // 08:22 UTC = 11:52 Tehran, 1405/05/23
    expect(formatDate('2026-08-14T08:22:00Z')).toContain('۱۴۰۵/۰۵/۲۳');
    expect(formatDate('2026-08-14T08:22:00Z')).toContain('۱۱:۵۲');
    expect(formatDate(null)).toBe('-');
  });
  it('describes time left and overdue', () => {
    expect(formatDuration(80)).toBe('۱ ساعت و ۲۰ دقیقه');
    expect(describeMinutesLeft(45)).toBe('۴۵ دقیقه مانده');
    expect(describeMinutesLeft(-120)).toBe('۲ ساعت تأخیر');
    expect(describeMinutesLeft(0)).toBe('۰ دقیقه تأخیر');
  });
});
