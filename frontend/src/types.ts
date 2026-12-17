export const CATEGORIES = [
  'delivery',
  'payment',
  'refund',
  'product_quality',
  'account',
  'other',
] as const;

export type Category = (typeof CATEGORIES)[number];

export interface Message {
  message_id: string;
  category: Category;
  is_urgent: boolean;
  order_ref: string | null;
  duplicate_of: string | null;
  customer_id: string;
  channel: string;
  received_at: string | null;
  /** Earliest answer in the message's resend group, if any. */
  answered_at: string | null;
  subject: string;
  body: string;
  high_severity: boolean;
  severity_hint: string | null;
  needs_attention: boolean;
  business_minutes_left: number | null;
  classified_by: 'llm' | 'rules';
}

/** Support calendar, as the backend uses it (see backend/app/sla.py). */
export interface BusinessCalendar {
  timezone: string;
  utc_offset_minutes: number;
  open: string;
  close: string;
  /** Date.getDay() numbering: Sunday = 0 ... Saturday = 6 */
  workdays: number[];
  /** YYYY-MM-DD, Tehran calendar days */
  holidays: string[];
}

export interface AnalyzeResult {
  total_unique_messages: number;
  category_counts: Record<Category, number>;
  urgent_message_ids: string[];
  messages: Message[];
  now: string;
  sla_business_hours: number;
  calendar: BusinessCalendar;
  warnings: string[];
  llm_usage: { from_cache: number; from_llm: number; failed: number; requests: number; error: string | null } | null;
}

export interface Draft {
  message_id: string;
  draft: string;
  language: 'fa' | 'en';
  blocked: boolean;
  warnings: string[];
}
