import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { MdAdd, MdDeleteOutline } from "react-icons/md";
import FieldLabel from "@/components/FieldLabel";
import ItemCombobox from "@/components/ItemCombobox";
import PageHeader from "@/components/PageHeader";
import { apiFetch, downloadInvoicePdf } from "@/lib/api";
import { formatPKR, today } from "@/lib/utils";
import { fromPaisa, invoiceTotals, parseAmountInput, parseQuantityInput } from "@/lib/money";
import type { InvoicePayload, Product } from "@/types/Invoice";
import type { CatalogItem, ItemListResponse } from "@/types/item";

const emptyProduct = (): Product => ({ quantity: 1, item: "", price: 0, total: 0 });

const COLUMNS = "grid grid-cols-[5rem_minmax(0,1fr)_8rem_8rem_2.5rem] items-center gap-3";

export default function NewInvoice() {
  // ?name=&prevAmount= are set by "Carry forward" on the invoices page.
  const [searchParams, setSearchParams] = useSearchParams();
  const [clientName, setClientName] = useState(searchParams.get("name") || "");
  const [invoiceDate, setInvoiceDate] = useState(today());
  const [products, setProducts] = useState<Product[]>([emptyProduct()]);
  const [previousAmount, setPreviousAmount] = useState(parseAmountInput(searchParams.get("prevAmount") ?? ""));
  const [paidAmount, setPaidAmount] = useState(0);
  const [paidAmountDate, setPaidAmountDate] = useState(today());
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(false);
  const [catalog, setCatalog] = useState<CatalogItem[]>([]);

  // Load the whole item catalog once so search is instant while billing.
  useEffect(() => {
    apiFetch<ItemListResponse>("/api/items?limit=1000")
      .then((data) => setCatalog(data.items))
      .catch((err) => console.error("Error loading items:", err));
  }, []);

  // All totals in integer paisa, computed exactly like the server does on save.
  const totals = invoiceTotals(products, previousAmount, paidAmount);
  const currentTotal = fromPaisa(totals.current);
  const grandTotal = fromPaisa(totals.grand);
  const remaining = fromPaisa(totals.remaining);

  function updateProduct(index: number, field: "item" | "quantity" | "price", value: number | string) {
    setProducts((prev) => prev.map((p, i) => (i === index ? { ...p, [field]: value } : p)));
  }

  function pickItem(index: number, item: CatalogItem) {
    setProducts((prev) => prev.map((p, i) => (i === index ? { ...p, item: item.name, price: Number(item.price) } : p)));
  }

  async function saveToCatalog(index: number, name: string) {
    try {
      const saved = await apiFetch<CatalogItem>("/api/items", {
        method: "POST",
        body: JSON.stringify({ name, price: products[index].price }),
      });
      setCatalog((prev) => [...prev, saved].sort((a, b) => a.name.localeCompare(b.name)));
      pickItem(index, saved);
      setNotice(`“${saved.name}” saved to your items.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save the item.");
    }
  }

  function reset() {
    setClientName("");
    setInvoiceDate(today());
    setProducts([emptyProduct()]);
    setPreviousAmount(0);
    setPaidAmount(0);
    setPaidAmountDate(today());
    setSearchParams({}, { replace: true });
  }

  async function submit() {
    setError("");
    setNotice("");
    if (!clientName.trim()) return setError("Enter the customer name.");
    if (!invoiceDate) return setError("Choose the invoice date.");
    if (!paidAmountDate) return setError("Choose the date of the payment.");
    if (totals.remaining < 0) return setError("Paid amount is larger than the total amount.");

    // Rows left completely empty (no item, no rate) are not saved.
    const lines = products
      .map((p, i) => ({ ...p, total: fromPaisa(totals.lineTotals[i]) }))
      .filter((p) => p.item.trim() !== "" || p.price !== 0);

    setLoading(true);
    // Dates go as YYYY-MM-DD exactly as picked, so no time-zone shift can change the day.
    const payload: InvoicePayload = {
      name: clientName,
      date: invoiceDate,
      products: lines,
      currentTotal,
      previousAmount,
      grandTotal,
      paidAmount,
      paidAmountDate,
      remainingAmount: remaining,
    };
    try {
      const { id } = await apiFetch<{ id: number }>("/api/invoices", { method: "POST", body: JSON.stringify(payload) });
      try {
        await downloadInvoicePdf(id);
        setNotice(`Invoice #${id} saved. The PDF has been downloaded.`);
      } catch (err) {
        console.error("Error downloading PDF:", err);
        setNotice(`Invoice #${id} saved, but the PDF could not be downloaded. Try again from the Invoices page.`);
      }
      reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Error saving invoice");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <PageHeader title="New invoice" description="Add the customer and items. The PDF downloads when you save." />

      {error && <p className="alert-error mb-6">{error}</p>}
      {notice && <p className="alert-success mb-6">{notice}</p>}

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          {/* Customer */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Customer</h2>
            </div>
            <div className="card-body grid gap-4 sm:grid-cols-2">
              <div>
                <FieldLabel en="Customer name" ur="نام" htmlFor="client" />
                <input
                  id="client"
                  type="text"
                  dir="auto"
                  className="input"
                  placeholder="e.g. Ahmed Khan"
                  value={clientName}
                  onChange={(e) => setClientName(e.target.value)}
                  required
                />
              </div>
              <div>
                <FieldLabel en="Invoice date" ur="تاریخ" htmlFor="invoice-date" />
                <input id="invoice-date" type="date" className="input" value={invoiceDate} onChange={(e) => setInvoiceDate(e.target.value)} />
              </div>
            </div>
          </section>

          {/* Items */}
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Items</h2>
              <Link to="/items" className="text-xs text-ink-muted hover:text-ink">
                Manage saved items →
              </Link>
            </div>
            <div className="overflow-x-auto">
              <div className="min-w-[36rem] p-5">
                <div className={`${COLUMNS} pb-2 text-xs font-semibold uppercase tracking-wide text-ink-muted`}>
                  <span><span className="lbl-en">Qty</span> <span lang="ur" className="ur-hint">تعداد</span></span>
                  <span><span className="lbl-en">Item</span> <span lang="ur" className="ur-hint">تفصیل</span></span>
                  <span><span className="lbl-en">Rate</span> <span lang="ur" className="ur-hint">ریٹ</span></span>
                  <span className="text-right"><span className="lbl-en">Amount</span> <span lang="ur" className="ur-hint">رقم</span></span>
                  <span />
                </div>
                <div className="space-y-2">
                  {products.map((product, index) => (
                    <div key={index} className={COLUMNS}>
                      <input
                        type="number"
                        min="0"
                        step="1"
                        inputMode="numeric"
                        aria-label="Quantity"
                        className="input text-center"
                        value={product.quantity}
                        onChange={(e) => updateProduct(index, "quantity", parseQuantityInput(e.target.value))}
                      />
                      <ItemCombobox
                        value={product.item}
                        catalog={catalog}
                        onChange={(text) => updateProduct(index, "item", text)}
                        onPick={(item) => pickItem(index, item)}
                        onSaveToCatalog={(name) => saveToCatalog(index, name)}
                        saveHint={`at ${formatPKR(product.price)}`}
                      />
                      <input
                        type="number"
                        min="0"
                        step="0.01"
                        inputMode="decimal"
                        aria-label="Rate"
                        className="input text-right"
                        value={product.price}
                        onChange={(e) => updateProduct(index, "price", parseAmountInput(e.target.value))}
                      />
                      <span className="text-right text-sm font-semibold tabular-nums text-ink">{fromPaisa(totals.lineTotals[index]).toFixed(2)}</span>
                      <button
                        type="button"
                        className="icon-btn hover:text-danger"
                        onClick={() => setProducts(products.filter((_, i) => i !== index))}
                        disabled={products.length === 1}
                        aria-label="Remove item"
                        title="Remove item"
                      >
                        <MdDeleteOutline />
                      </button>
                    </div>
                  ))}
                </div>
                <button type="button" onClick={() => setProducts([...products, emptyProduct()])} className="btn-secondary mt-4">
                  <MdAdd className="text-lg" /> Add item
                </button>
              </div>
            </div>
          </section>
        </div>

        {/* Summary */}
        <aside className="lg:sticky lg:top-10 lg:self-start">
          <section className="card">
            <div className="card-header">
              <h2 className="card-title">Summary</h2>
            </div>
            <div className="card-body space-y-5">
              <SummaryRow en="Current total" ur="موجودہ رقم" value={formatPKR(currentTotal)} />

              <div>
                <FieldLabel en="Previous balance" ur="سابقہ رقم" htmlFor="previous" />
                <input
                  id="previous"
                  type="number"
                  min="0"
                  className="input text-right"
                  value={previousAmount}
                  step="0.01"
                  onChange={(e) => setPreviousAmount(parseAmountInput(e.target.value))}
                />
              </div>

              <div className="rounded-xl bg-raised p-4">
                <SummaryRow en="Grand total" ur="کل رقم" value={formatPKR(grandTotal)} strong />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <FieldLabel en="Paid" ur="وصول" htmlFor="paid" />
                  <input
                    id="paid"
                    type="number"
                    min="0"
                    className="input text-right"
                    value={paidAmount}
                    step="0.01"
                    onChange={(e) => setPaidAmount(parseAmountInput(e.target.value))}
                  />
                </div>
                <div>
                  <FieldLabel en="Paid on" ur="تاریخ" htmlFor="paid-date" />
                  <input id="paid-date" type="date" className="input" value={paidAmountDate} onChange={(e) => setPaidAmountDate(e.target.value)} />
                </div>
              </div>

              <div className="border-t border-line pt-4">
                <SummaryRow
                  en="Remaining"
                  ur="بقایا"
                  value={formatPKR(remaining)}
                  strong
                  tone={totals.remaining < 0 ? "text-danger" : totals.remaining === 0 ? "text-success" : "text-warning"}
                />
              </div>

              <button type="button" onClick={submit} disabled={loading} className="btn-primary w-full py-3 text-base">
                {loading ? "Saving invoice…" : "Save & download PDF"}
              </button>
            </div>
          </section>
        </aside>
      </div>
    </>
  );
}

function SummaryRow({ en, ur, value, strong, tone }: { en: string; ur: string; value: string; strong?: boolean; tone?: string }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <p className={`text-sm ${strong ? "font-semibold text-ink" : "text-ink-muted"}`}>
        <span className="lbl-en">{en}</span>
        <span lang="ur" className="ur-hint ml-2">
          {ur}
        </span>
      </p>
      <p className={`tabular-nums ${strong ? "text-xl font-bold" : "font-semibold"} ${tone ?? "text-ink"}`}>{value}</p>
    </div>
  );
}
