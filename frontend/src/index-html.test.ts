// @vitest-environment node
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

describe('index.html', () => {
  it('sets the whole page to Persian, right to left', () => {
    const html = readFileSync(resolve(__dirname, '../index.html'), 'utf-8');
    expect(html).toMatch(/<html[^>]*\blang="fa"/);
    expect(html).toMatch(/<html[^>]*\bdir="rtl"/);
  });
});
