import { useState } from "react";
import { MdTranslate } from "react-icons/md";
import { getLabelMode, setLabelMode, type LabelMode } from "@/lib/labels";

const OPTIONS: { mode: LabelMode; text: string; title: string; urdu?: boolean }[] = [
  { mode: "en", text: "English", title: "Show labels in English" },
  { mode: "both", text: "Both", title: "Show English and Urdu labels" },
  { mode: "ur", text: "اردو", title: "Show labels in Urdu", urdu: true },
];

// Segmented switch for the label language, next to the theme switch.
export default function LabelToggle({ className = "" }: { className?: string }) {
  const [mode, setMode] = useState<LabelMode>(getLabelMode);

  return (
    <div className={`flex items-center gap-2 px-3 py-1 ${className}`}>
      <MdTranslate className="shrink-0 text-xl text-ink-muted" aria-hidden />
      <div role="radiogroup" aria-label="Label language" className="grid flex-1 grid-cols-3 rounded-lg border border-line bg-raised p-0.5">
        {OPTIONS.map((option) => {
          const active = option.mode === mode;
          return (
            <button
              key={option.mode}
              type="button"
              role="radio"
              aria-checked={active}
              title={option.title}
              onClick={() => {
                setLabelMode(option.mode);
                setMode(option.mode);
              }}
              className={`rounded-md px-1.5 py-1 text-xs font-semibold transition ${
                active ? "bg-surface text-brand-ink shadow-sm ring-1 ring-line" : "text-ink-muted hover:text-ink"
              }`}
            >
              {option.urdu ? (
                <span lang="ur" className="text-sm leading-none">
                  {option.text}
                </span>
              ) : (
                option.text
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}
