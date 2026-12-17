import { useState, type FormEvent } from 'react';

interface Props {
  onSubmit: (file: File) => void;
  loading: boolean;
}

export default function UploadForm({ onSubmit, loading }: Props) {
  const [file, setFile] = useState<File | null>(null);

  function submit(e: FormEvent) {
    e.preventDefault();
    if (file) onSubmit(file);
  }

  return (
    <form className="card upload" onSubmit={submit}>
      <label>
        فایل خروجی روزانه (CSV)
        <input
          data-testid="upload-input"
          type="file"
          accept=".csv,text/csv"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
        />
      </label>
      <button type="submit" data-testid="analyze-button" disabled={!file || loading}>
        {loading ? 'در حال تحلیل…' : 'تحلیل'}
      </button>
    </form>
  );
}
