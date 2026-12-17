import type { Category } from './types';

const PERSIAN_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

/** Latin digits to Persian digits; everything else unchanged. */
export function toFaDigits(value: string | number): string {
  return String(value).replace(/[0-9]/g, (d) => PERSIAN_DIGITS[Number(d)]);
}

const numberFormat = new Intl.NumberFormat('fa-IR');

export function formatNumber(n: number): string {
  return numberFormat.format(n);
}

export function formatPercent(part: number, total: number): string {
  const value = total ? (part / total) * 100 : 0;
  return `${toFaDigits(value.toFixed(1))}٪`;
}

export const CATEGORY_LABELS: Record<Category, string> = {
  delivery: 'ارسال و تحویل',
  payment: 'پرداخت',
  refund: 'بازگشت وجه و مرجوعی',
  product_quality: 'کیفیت کالا',
  account: 'حساب کاربری',
  other: 'سایر',
};

export function formatCategory(cat: string): string {
  return CATEGORY_LABELS[cat as Category] ?? cat;
}

export const CHANNEL_LABELS: Record<string, string> = {
  app: 'اپلیکیشن',
  web_form: 'فرم سایت',
  email: 'ایمیل',
  telegram: 'تلگرام',
  instagram: 'اینستاگرام',
};

export function formatChannel(channel: string): string {
  return CHANNEL_LABELS[channel] ?? channel ?? '-';
}

const dateFormat = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
  timeZone: 'Asia/Tehran',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

/** Jalali date and Tehran time, e.g. ۱۴۰۵/۰۵/۲۳، ۱۱:۵۲ */
export function formatDate(iso: string | null): string {
  if (!iso) return '-';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return dateFormat.format(d);
}

/** Business minutes as Persian text, e.g. "۱ ساعت و ۲۰ دقیقه". */
export function formatDuration(minutes: number): string {
  const abs = Math.abs(Math.round(minutes));
  const h = Math.floor(abs / 60);
  const m = abs % 60;
  if (h && m) return `${toFaDigits(h)} ساعت و ${toFaDigits(m)} دقیقه`;
  if (h) return `${toFaDigits(h)} ساعت`;
  return `${toFaDigits(m)} دقیقه`;
}

/** "۲۰ دقیقه مانده" / "۱ ساعت تأخیر" for the 2-business-hour promise. */
export function describeMinutesLeft(minutes: number): string {
  return minutes > 0 ? `${formatDuration(minutes)} مانده` : `${formatDuration(minutes)} تأخیر`;
}
