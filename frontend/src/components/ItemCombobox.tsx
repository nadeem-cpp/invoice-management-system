import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { MdAdd } from "react-icons/md";
import { formatPKR } from "@/lib/utils";
import type { CatalogItem } from "@/types/item";

const MAX_RESULTS = 8;

const normalize = (s: string) => s.split(/\s+/).filter(Boolean).join(" ").toLocaleLowerCase();

// Matches anywhere in the name; names that start with the query come first.
export function searchCatalog(catalog: CatalogItem[], query: string): CatalogItem[] {
  const q = normalize(query);
  if (!q) return catalog.slice(0, MAX_RESULTS);
  const starts: CatalogItem[] = [];
  const contains: CatalogItem[] = [];
  for (const item of catalog) {
    const name = normalize(item.name);
    if (name.startsWith(q)) starts.push(item);
    else if (name.includes(q)) contains.push(item);
  }
  return [...starts, ...contains].slice(0, MAX_RESULTS);
}

type Option = { kind: "item"; item: CatalogItem } | { kind: "add"; name: string };

type Props = {
  value: string;
  catalog: CatalogItem[];
  onChange: (text: string) => void;
  onPick: (item: CatalogItem) => void;
  onSaveToCatalog?: (name: string) => Promise<void>; // offered when the typed text isn't saved yet
  saveHint?: string; // e.g. the rate that will be saved
};

export default function ItemCombobox({ value, catalog, onChange, onPick, onSaveToCatalog, saveHint }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const listRef = useRef<HTMLUListElement>(null);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [saving, setSaving] = useState(false);
  const [rect, setRect] = useState<DOMRect | null>(null);

  const options: Option[] = useMemo(() => {
    const matches = searchCatalog(catalog, value);
    const list: Option[] = matches.map((item) => ({ kind: "item", item }));
    const typed = value.trim();
    const exact = catalog.some((i) => normalize(i.name) === normalize(typed));
    if (typed && !exact && onSaveToCatalog) list.push({ kind: "add", name: typed });
    return list;
  }, [catalog, value, onSaveToCatalog]);

  useEffect(() => setActive(0), [value]);

  // Keep the floating list under the input while the page or table scrolls.
  useLayoutEffect(() => {
    if (!open) return;
    const update = () => inputRef.current && setRect(inputRef.current.getBoundingClientRect());
    update();
    window.addEventListener("scroll", update, true);
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update, true);
      window.removeEventListener("resize", update);
    };
  }, [open]);

  useEffect(() => {
    listRef.current?.querySelector<HTMLElement>(`[data-index="${active}"]`)?.scrollIntoView({ block: "nearest" });
  }, [active]);

  async function choose(option: Option) {
    if (option.kind === "item") {
      onPick(option.item);
      setOpen(false);
      return;
    }
    if (!onSaveToCatalog) return;
    setSaving(true);
    try {
      await onSaveToCatalog(option.name);
      setOpen(false);
    } finally {
      setSaving(false);
    }
  }

  function onKeyDown(e: React.KeyboardEvent<HTMLInputElement>) {
    if (!open && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
      setOpen(true);
      e.preventDefault();
      return;
    }
    if (!open || options.length === 0) return;
    if (e.key === "ArrowDown") {
      setActive((i) => (i + 1) % options.length);
      e.preventDefault();
    } else if (e.key === "ArrowUp") {
      setActive((i) => (i - 1 + options.length) % options.length);
      e.preventDefault();
    } else if (e.key === "Enter") {
      choose(options[active]);
      e.preventDefault();
    } else if (e.key === "Escape") {
      setOpen(false);
      e.preventDefault();
    }
  }

  const listId = useMemo(() => `items-${Math.random().toString(36).slice(2)}`, []);
  const showList = open && rect && (options.length > 0 || catalog.length === 0);

  return (
    <>
      <input
        ref={inputRef}
        type="text"
        dir="auto"
        role="combobox"
        aria-expanded={!!showList}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-label="Item"
        placeholder={catalog.length ? "Search saved items or type…" : "Item description"}
        className="input"
        value={value}
        onChange={(e) => {
          onChange(e.target.value);
          setOpen(true);
        }}
        onFocus={() => setOpen(true)}
        onBlur={() => setOpen(false)}
        onKeyDown={onKeyDown}
        autoComplete="off"
      />
      {showList &&
        createPortal(
          <ul
            ref={listRef}
            id={listId}
            role="listbox"
            className="fixed z-[60] max-h-72 overflow-y-auto rounded-xl border border-line bg-surface p-1 shadow-2xl shadow-ink/20"
            style={{ top: rect.bottom + 4, left: rect.left, width: Math.max(rect.width, 280) }}
            // Keep focus in the input so blur doesn't close the list before the click lands.
            onMouseDown={(e) => e.preventDefault()}
          >
            {catalog.length === 0 && options.length === 0 && (
              <li className="px-3 py-2 text-sm text-ink-subtle">No saved items yet. Type an item, then save it here.</li>
            )}
            {options.map((option, index) => (
              <li
                key={option.kind === "item" ? option.item.id : "add"}
                data-index={index}
                role="option"
                aria-selected={index === active}
                onMouseEnter={() => setActive(index)}
                onClick={() => choose(option)}
                className={`flex cursor-pointer items-center justify-between gap-3 rounded-lg px-3 py-2 text-sm ${
                  index === active ? "bg-brand/10 text-ink" : "text-ink-muted"
                } ${option.kind === "add" ? "mt-1 border-t border-line" : ""}`}
              >
                {option.kind === "item" ? (
                  <>
                    <span dir="auto" className="truncate">
                      {option.item.name}
                    </span>
                    <span className="shrink-0 tabular-nums text-ink-muted">{formatPKR(option.item.price)}</span>
                  </>
                ) : (
                  <span className="flex min-w-0 items-start gap-2 text-brand-ink">
                    <MdAdd className="mt-0.5 shrink-0 text-lg" />
                    <span className="min-w-0 break-words">
                      {saving ? "Saving…" : <>Save “<span dir="auto">{option.name}</span>” to items</>}
                      {saveHint && !saving && <span className="block text-xs text-ink-subtle">{saveHint}</span>}
                    </span>
                  </span>
                )}
              </li>
            ))}
          </ul>,
          document.body
        )}
    </>
  );
}
