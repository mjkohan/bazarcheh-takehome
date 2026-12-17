import type { Message } from './types';

/** A message with neutral defaults, for tests. */
export function makeMessage(overrides: Partial<Message> = {}): Message {
  return {
    message_id: 'M1',
    category: 'delivery',
    is_urgent: false,
    order_ref: null,
    duplicate_of: null,
    customer_id: 'C1',
    channel: 'email',
    received_at: '2026-10-26T06:00:00Z',
    answered_at: null,
    subject: 'subject',
    body: 'body',
    high_severity: false,
    severity_hint: 'low',
    needs_attention: false,
    business_minutes_left: null,
    classified_by: 'rules',
    ...overrides,
  };
}
