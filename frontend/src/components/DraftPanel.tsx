import type { Draft } from '../types';
import { CheckIcon, CopyIcon, SparkIcon } from './icons';

export type DraftState =
  | { status: 'loading' }
  | { status: 'ready'; draft: Draft; text: string; copied: boolean }
  | { status: 'failed'; reason: string; text: string; copied: boolean };

interface Props {
  state: DraftState;
  onChange: (text: string) => void;
  onApprove: () => void;
}

const LANGUAGE_LABELS: Record<string, string> = { fa: 'فارسی', en: 'English' };

/**
 * Editable AI draft. Nothing is sent: "approve" only copies Sara's final text.
 * A blocked or failed draft shows why and leaves an empty box to write by hand.
 */
export default function DraftPanel({ state, onChange, onApprove }: Props) {
  if (state.status === 'loading') {
    return (
      <div className="draft-panel">
        <p className="draft-loading" role="status">
          <span className="spinner" aria-hidden="true" /> در حال نوشتن پیش‌نویس…
        </p>
      </div>
    );
  }
  const blocked = state.status === 'failed' || state.draft.blocked;
  const reasons = state.status === 'failed' ? [state.reason] : blocked ? state.draft.warnings : [];
  const notes = state.status === 'ready' && !blocked ? state.draft.warnings : [];
  const language = state.status === 'ready' ? state.draft.language : undefined;

  return (
    <div className="draft-panel">
      {!blocked && (
        <p className="draft-head">
          <SparkIcon />
          پیش‌نویس هوش مصنوعی؛ پیش از تأیید بازبینی و ویرایش کنید.
          {language && LANGUAGE_LABELS[language] && <span className="chip">{LANGUAGE_LABELS[language]}</span>}
        </p>
      )}
      {blocked && (
        <div className="draft-warning" data-testid="draft-warning" role="alert">
          پیش‌نویس امنی ساخته نشد؛ لطفاً پاسخ را خودتان بنویسید.
          {reasons.length > 0 && (
            <ul>
              {reasons.map((r) => (
                <li key={r} dir="auto">
                  {r}
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
      {notes.map((n) => (
        <p key={n} className="notice warn" data-testid="draft-note" dir="auto">
          {n}
        </p>
      ))}
      <textarea
        data-testid="draft-text"
        aria-label="متن پاسخ"
        dir={language === 'en' ? 'ltr' : language === 'fa' ? 'rtl' : 'auto'}
        lang={language}
        value={state.text}
        placeholder={blocked ? 'پاسخ را اینجا بنویسید' : undefined}
        onChange={(e) => onChange(e.target.value)}
      />
      <div className="draft-actions">
        <button type="button" data-testid="draft-approve" disabled={!state.text.trim()} onClick={onApprove}>
          {state.copied ? <CheckIcon /> : <CopyIcon />}
          تأیید و کپی متن
        </button>
        <span className="muted small">چیزی ارسال نمی‌شود؛ متن نهایی فقط کپی می‌شود.</span>
        {state.copied && (
          <span className="copied" role="status">
            کپی شد ✓
          </span>
        )}
      </div>
    </div>
  );
}
