// Label language: English, Urdu, or both side by side (the default). Saved per browser.
// It sets data-labels on <html>; index.css hides the other language's labels:
//   English parts are marked .lbl-en, Urdu parts use .ur-hint.
// index.html runs the same logic before React loads, so the page never flashes.

export type LabelMode = "en" | "both" | "ur";

const KEY = "label_lang";

export function getLabelMode(): LabelMode {
  try {
    const saved = localStorage.getItem(KEY);
    if (saved === "en" || saved === "ur" || saved === "both") return saved;
  } catch {
    /* storage unavailable: use the default */
  }
  return "both";
}

export function setLabelMode(mode: LabelMode) {
  try {
    localStorage.setItem(KEY, mode);
  } catch {
    /* still applies for this visit */
  }
  document.documentElement.dataset.labels = mode;
}
