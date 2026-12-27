import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";
import { MdAdd, MdChevronLeft, MdChevronRight, MdDownload, MdEdit, MdForward, MdSearch } from "react-icons/md";
import EditPaymentModal from "@/components/EditPaymentModal";
import PageHeader from "@/components/PageHeader";
import { apiFetch, downloadInvoicePdf } from "@/lib/api";
import { formatDate, formatPKR } from "@/lib/utils";
import type { InvoiceSummary } from "@/types/Invoice";

const LIMIT = 20;

type ListResponse = { invoices: InvoiceSummary[]; totalPages: number; currentPage: number; total: number };

function StatusBadge({ invoice }: { invoice: InvoiceSummary }) {
  const remaining = Number(invoice.remainingAmount);
  const [label, cls] =
    remaining <= 0
      ? ["Paid", "bg-success/10 text-success ring-success/30"]
      : Number(invoice.paidAmount) > 0
        ? ["Partial", "bg-warning/10 text-warning ring-warning/30"]
        : ["Unpaid", "bg-danger/10 text-danger ring-danger/30"];
  return <span className={`inline-flex rounded-full px-2 py-0.5 text-xs font-semibold ring-1 ring-inset ${cls}`}>{label}</span>;
}

export default function Invoices() {
  const navigate = useNavigate();
  const [invoices, setInvoices] = useState<InvoiceSummary[]>([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [editing, setEditing] = useState<InvoiceSummary | null>(null);

  // Debounce the search box and go back to page 1 when it changes.
  useEffect(() => {
    const t = setTimeout(() => {
      setQuery(search.trim());
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (query) params.set("name", query);
      const data = await apiFetch<ListResponse>(`/api/invoices?${params}`);
      setInvoices(data.invoices);
      setTotalPages(Math.max(data.totalPages, 1));
      setTotal(data.total);
    } catch (err) {
      console.error("Error fetching invoices:", err);
      setError("Could not load invoices.");
    } finally {
      setLoading(false);
    }
  }, [page, query]);

  useEffect(() => {
    load();
  }, [load]);

  function download(id: number) {
    setDownloadingId(id);
    downloadInvoicePdf(id)
      .catch((err) => console.error("Error downloading PDF:", err))
      .finally(() => setDownloadingId(null));
  }

  // Start a new invoice for the same customer, carrying the remaining balance forward.
  function carryForward(invoice: InvoiceSummary) {
    const params = new URLSearchParams({ name: invoice.name, prevAmount: String(invoice.remainingAmount) });
    navigate(`/dashboard?${params}`);
  }

  return (
    <>
      <PageHeader
        title="Invoices"
        description={total ? `${total} ${total === 1 ? "invoice" : "invoices"}${query ? ` matching “${query}”` : ""}` : "All invoices you have created"}
        actions={
          <Link to="/dashboard" className="btn-primary">
            <MdAdd className="text-lg" /> New invoice
          </Link>
        }
      />

      <div className="card">
        <div className="flex flex-col gap-3 border-b border-line p-4 sm:flex-row sm:items-center">
          <div className="relative flex-1 sm:max-w-sm">
            <MdSearch className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-lg text-ink-subtle" />
            <input
              type="search"
              dir="auto"
              placeholder="Search by customer name…"
              className="input pl-9"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          {search && (
            <button onClick={() => setSearch("")} className="btn-ghost self-start sm:self-auto">
              Clear
            </button>
          )}
        </div>

        {error && <p className="alert-error m-4">{error}</p>}

        <div className="overflow-x-auto">
          <table className="w-full min-w-[56rem] text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-ink-muted">
                <Th>#</Th>
                <Th><span className="lbl-en">Customer</span> <span lang="ur" className="ur-hint">نام</span></Th>
                <Th><span className="lbl-en">Date</span> <span lang="ur" className="ur-hint">تاریخ</span></Th>
                <Th right><span className="lbl-en">Current</span> <span lang="ur" className="ur-hint">موجودہ</span></Th>
                <Th right><span className="lbl-en">Total</span> <span lang="ur" className="ur-hint">کل رقم</span></Th>
                <Th right><span className="lbl-en">Paid</span> <span lang="ur" className="ur-hint">وصول</span></Th>
                <Th right><span className="lbl-en">Remaining</span> <span lang="ur" className="ur-hint">بقایا</span></Th>
                <Th>Status</Th>
                <Th right>Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {invoices.map((invoice) => (
                <tr key={invoice.id} className="transition hover:bg-raised">
                  <td className="px-4 py-3 font-mono text-xs text-ink-subtle">{invoice.id}</td>
                  <td className="px-4 py-3 font-medium text-ink">
                    <span dir="auto">{invoice.name}</span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-ink-muted">{formatDate(invoice.date)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-ink-muted">{formatPKR(invoice.currentTotal)}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-semibold tabular-nums text-ink">{formatPKR(invoice.grandTotal)}</td>
                  <td className={`whitespace-nowrap px-4 py-3 text-right tabular-nums ${Number(invoice.paidAmount) > 0 ? "text-success" : "text-ink-subtle"}`}>{formatPKR(invoice.paidAmount)}</td>
                  <td className={`whitespace-nowrap px-4 py-3 text-right tabular-nums ${Number(invoice.remainingAmount) > 0 ? "text-warning" : "text-ink-subtle"}`}>{formatPKR(invoice.remainingAmount)}</td>
                  <td className="px-4 py-3">
                    <StatusBadge invoice={invoice} />
                  </td>
                  <td className="px-4 py-2">
                    <div className="flex justify-end gap-1">
                      <button onClick={() => download(invoice.id)} className="icon-btn" title="Download PDF" aria-label="Download PDF" disabled={downloadingId === invoice.id}>
                        {downloadingId === invoice.id ? <span className="text-xs">…</span> : <MdDownload />}
                      </button>
                      <button onClick={() => setEditing(invoice)} className="icon-btn" title="Record payment" aria-label="Record payment">
                        <MdEdit />
                      </button>
                      <button onClick={() => carryForward(invoice)} className="icon-btn" title="New invoice with this balance" aria-label="New invoice with this balance">
                        <MdForward />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {invoices.length === 0 && (
                <tr>
                  <td colSpan={9} className="px-4 py-16 text-center text-ink-subtle">
                    {loading ? "Loading invoices…" : query ? "No invoices match your search." : "No invoices yet. Create your first one."}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        <div className="flex items-center justify-between border-t border-line px-4 py-3 text-sm text-ink-muted">
          <span>
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-2">
            <button onClick={() => setPage(page - 1)} disabled={page <= 1 || loading} className="btn-secondary px-3">
              <MdChevronLeft className="text-lg" /> Previous
            </button>
            <button onClick={() => setPage(page + 1)} disabled={page >= totalPages || loading} className="btn-secondary px-3">
              Next <MdChevronRight className="text-lg" />
            </button>
          </div>
        </div>
      </div>

      {editing && (
        <EditPaymentModal
          invoice={editing}
          onClose={() => setEditing(null)}
          onSaved={() => {
            setEditing(null);
            load();
          }}
        />
      )}
    </>
  );
}

function Th({ children, right }: { children: React.ReactNode; right?: boolean }) {
  return <th className={`whitespace-nowrap px-4 py-3 font-semibold ${right ? "text-right" : ""}`}>{children}</th>;
}
