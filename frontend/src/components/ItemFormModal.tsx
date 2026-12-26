import { useEffect, useState } from "react";
import { MdClose } from "react-icons/md";
import FieldLabel from "./FieldLabel";
import { apiFetch } from "@/lib/api";
import type { CatalogItem } from "@/types/item";
import { parseAmountInput } from "@/lib/money";

type Props = {
  item?: CatalogItem | null; // edit when given, add otherwise
  onClose: () => void;
  onSaved: (item: CatalogItem) => void;
};

export default function ItemFormModal({ item, onClose, onSaved }: Props) {
  const [name, setName] = useState(item?.name ?? "");
  const [price, setPrice] = useState<number>(item ? Number(item.price) : 0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return setError("Enter the item name.");
    setLoading(true);
    setError("");
    try {
      const saved = await apiFetch<CatalogItem>(item ? `/api/items/${item.id}` : "/api/items", {
        method: item ? "PUT" : "POST",
        body: JSON.stringify({ name, price }),
      });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the item.");
      setLoading(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 backdrop-blur-sm" onClick={onClose}>
      <form
        onSubmit={save}
        onClick={(e) => e.stopPropagation()}
        className="card w-full max-w-md bg-surface"
        role="dialog"
        aria-modal="true"
        aria-labelledby="item-title"
      >
        <div className="card-header">
          <h2 id="item-title" className="card-title">
            {item ? "Edit item" : "Add item"}
          </h2>
          <button type="button" onClick={onClose} className="icon-btn" aria-label="Close">
            <MdClose />
          </button>
        </div>

        <div className="card-body space-y-4">
          {error && <p className="alert-error">{error}</p>}
          <div>
            <FieldLabel en="Item name" ur="تفصیل" htmlFor="item-name" />
            <input
              id="item-name"
              type="text"
              dir="auto"
              className="input"
              placeholder="e.g. Basmati rice 5kg"
              value={name}
              onChange={(e) => setName(e.target.value)}
              autoFocus
            />
          </div>
          <div>
            <FieldLabel en="Default rate (PKR)" ur="ریٹ" htmlFor="item-price" />
            <input
              id="item-price"
              type="number"
              min="0"
              step="0.01"
              className="input text-right"
              value={price}
              onChange={(e) => setPrice(parseAmountInput(e.target.value))}
            />
            <p className="mt-1.5 text-sm text-ink-subtle">Filled in automatically when you pick this item on an invoice. You can still change it per invoice.</p>
          </div>
        </div>

        <div className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <button type="button" onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button type="submit" disabled={loading} className="btn-primary">
            {loading ? "Saving…" : item ? "Save changes" : "Add item"}
          </button>
        </div>
      </form>
    </div>
  );
}
