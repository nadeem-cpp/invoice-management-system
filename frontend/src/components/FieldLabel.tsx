// English label with the Urdu wording beside it. The label language switch can show
// either one alone (see src/lib/labels.ts).
export default function FieldLabel({ en, ur, htmlFor }: { en: string; ur?: string; htmlFor?: string }) {
  return (
    <label htmlFor={htmlFor} className="mb-1.5 flex items-center justify-between gap-2 text-sm font-medium text-ink-muted">
      {/* Hidden in Urdu mode only when there is an Urdu label to show instead. */}
      <span className={ur ? "lbl-en" : undefined}>{en}</span>
      {ur && (
        <span lang="ur" className="ur-hint ml-auto">
          {ur}
        </span>
      )}
    </label>
  );
}
