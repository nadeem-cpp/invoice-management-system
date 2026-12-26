import { useEffect, useState } from "react";
import { MdClose } from "react-icons/md";
import FieldLabel from "./FieldLabel";
import { apiFetch } from "@/lib/api";
import { formatPKR, serverDateToInput } from "@/lib/utils";
import { fromPaisa, parseAmountInput, toPaisa } from "@/lib/money";
import type { InvoiceSummary } from "@/types/Invoice";

type Props = { invoice: InvoiceSummary; onClose: () => void; onSaved: () => void };

export default function EditPaymentModal({ invoice, onClose, onSaved }: Props) {
  const [paidAmount, setPaidAmount] = useState(Number(invoice.paidAmount));
  const [paidAmountDate, setPaidAmountDate] = useState(serverDateToInput(invoice.paidAmountDate));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const grandPaisa = toPaisa(invoice.grandTotal);
  const remainingPaisa = grandPaisa - toPaisa(paidAmount);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (remainingPaisa < 0) return setError("Paid amount is larger than the total amount.");
    if (!paidAmountDate) return setError("Choose the payment date.");
    setLoading(true);
    setError("");
    try {
      await apiFetch("/api/invoices", {
        method: "PUT",
        body: JSON.stringify({ id: invoice.id, paidAmount, paidAmountDate }),
      });
      onSaved();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error while updating invoice.");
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
        aria-labelledby="payment-title"
      >
        <div className="card-header">
          <div>
            <h2 id="payment-title" className="card-title">
              Record payment
            </h2>
            <p className="text-xs text-ink-muted">
              Invoice #{invoice.id} · <span dir="auto">{invoice.name}</span>
            </p>
          </div>
          <button type="button" onClick={onClose} className="icon-btn" aria-label="Close">
            <MdClose />
          </button>
        </div>

        <div className="card-body space-y-4">
          {error && <p className="alert-error">{error}</p>}

          <div className="flex justify-between rounded-xl bg-raised p-4 text-sm">
            <span className="text-ink-muted">Grand total</span>
            <span className="font-semibold tabular-nums text-ink">{formatPKR(fromPaisa(grandPaisa))}</span>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel en="Paid amount" ur="وصول رقم" htmlFor="edit-paid" />
              <input
                id="edit-paid"
                type="number"
                min="0"
                className="input text-right"
                value={paidAmount}
                step="0.01"
                onChange={(e) => setPaidAmount(parseAmountInput(e.target.value))}
                autoFocus
              />
            </div>
            <div>
              <FieldLabel en="Paid on" ur="تاریخ" htmlFor="edit-date" />
              <input id="edit-date" type="date" className="input" value={paidAmountDate} onChange={(e) => setPaidAmountDate(e.target.value)} />
            </div>
          </div>

          <div className="flex justify-between text-sm">
            <span className="text-ink-muted">Remaining after this</span>
            <span className={`font-semibold tabular-nums ${remainingPaisa < 0 ? "text-danger" : remainingPaisa === 0 ? "text-success" : "text-warning"}`}>
              {formatPKR(fromPaisa(remainingPaisa))}
            </span>
          </div>
        </div>

        <div className="flex justify-end gap-2 border-t border-line px-5 py-4">
          <button type="button" onClick={onClose} className="btn-ghost">
            Cancel
          </button>
          <button type="submit" disabled={loading} className="btn-primary">
            {loading ? "Saving…" : "Save payment"}
          </button>
        </div>
      </form>
    </div>
  );
}
