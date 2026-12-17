import type { AnalyzeResult, Draft } from './types';

async function errorText(res: Response): Promise<string> {
  try {
    const data = await res.json();
    return typeof data?.detail === 'string' ? data.detail : JSON.stringify(data);
  } catch {
    return res.statusText;
  }
}

export async function analyze(file: File): Promise<AnalyzeResult> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch('/api/analyze', { method: 'POST', body: form });
  if (!res.ok) {
    throw new Error(`تحلیل فایل ناموفق بود (${res.status}): ${await errorText(res)}`);
  }
  return res.json();
}

export async function requestDraft(m: {
  message_id: string;
  customer_id: string;
  subject: string;
  body: string;
}): Promise<Draft> {
  const res = await fetch('/api/draft', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(m),
  });
  if (!res.ok) {
    throw new Error(`Draft failed (${res.status})`);
  }
  return res.json();
}
