import { useState, type DragEvent, type FormEvent } from 'react';
import { UploadIcon } from './icons';

interface Props {
  onSubmit: (file: File) => void;
  loading: boolean;
  /** Large welcome layout before the first export is loaded. */
  hero?: boolean;
}

export default function UploadForm({ onSubmit, loading, hero = false }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (file) onSubmit(file);
  }

  function onDrop(e: DragEvent<HTMLLabelElement>) {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files?.[0];
    if (dropped) setFile(dropped);
  }

  return (
    <form className={`card upload${hero ? ' hero' : ''}`} onSubmit={submit}>
      {hero && (
        <div>
          <p className="hero-title">خروجی امروز را بارگذاری کنید</p>
          <p className="muted">
            فایل CSV پیام‌ها را انتخاب کنید تا پیام‌های فوری، دسته‌بندی مشکلات و آمار دقیق را ببینید.
          </p>
        </div>
      )}
      <label
        className={`dropzone${dragging ? ' dragging' : ''}`}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <span className="dropzone-icon">
          <UploadIcon />
        </span>
        <span className="dropzone-text">
          <span className="dropzone-title">
            {file ? 'فایل انتخاب شد' : 'فایل خروجی روزانه (CSV) را انتخاب کنید یا اینجا رها کنید'}
          </span>
          <span className="dropzone-file" dir="auto">
            {file ? file.name : 'فقط فایل ‎.csv'}
          </span>
        </span>
        <input
          className="sr-only"
          data-testid="upload-input"
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
      </label>
      <button type="submit" data-testid="analyze-button" disabled={!file || loading}>
        {loading ? (
          <>
            <span className="spinner" aria-hidden="true" /> در حال تحلیل…
          </>
        ) : (
          'تحلیل'
        )}
      </button>
    </form>
  );
}
