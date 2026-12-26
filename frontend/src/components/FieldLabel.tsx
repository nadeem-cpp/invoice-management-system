// English label with the original Urdu wording beside it.
export default function FieldLabel({ en, ur, htmlFor }: { en: string; ur?: string; htmlFor?: string }) {
  return (
    <label htmlFor={htmlFor} className="mb-1.5 flex items-center justify-between gap-2 text-sm font-medium text-ink-muted">
      <span>{en}</span>
      {ur && (
        <span lang="ur" className="ur-hint">
          {ur}
        </span>
      )}
    </label>
  );
}
