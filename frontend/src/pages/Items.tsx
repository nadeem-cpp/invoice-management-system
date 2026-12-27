import { useCallback, useEffect, useState } from "react";
import { MdAdd, MdChevronLeft, MdChevronRight, MdDeleteOutline, MdEdit, MdInventory2, MdSearch } from "react-icons/md";
import ItemFormModal from "@/components/ItemFormModal";
import PageHeader from "@/components/PageHeader";
import { apiFetch } from "@/lib/api";
import { formatPKR } from "@/lib/utils";
import type { CatalogItem, ItemListResponse } from "@/types/item";

const LIMIT = 50;

export default function Items() {
  const [items, setItems] = useState<CatalogItem[]>([]);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState<CatalogItem | null | undefined>(undefined); // undefined = closed, null = new
  const [deletingId, setDeletingId] = useState<number | null>(null);

  useEffect(() => {
    const t = setTimeout(() => {
      setQuery(search.trim());
      setPage(1);
    }, 250);
    return () => clearTimeout(t);
  }, [search]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const params = new URLSearchParams({ page: String(page), limit: String(LIMIT) });
      if (query) params.set("q", query);
      const data = await apiFetch<ItemListResponse>(`/api/items?${params}`);
      setItems(data.items);
      setTotal(data.total);
      setTotalPages(Math.max(data.totalPages, 1));
    } catch (err) {
      console.error("Error loading items:", err);
      setError("Could not load items.");
    } finally {
      setLoading(false);
    }
  }, [page, query]);

  useEffect(() => {
    load();
  }, [load]);

  async function remove(item: CatalogItem) {
    if (!window.confirm(`Delete “${item.name}”? Existing invoices keep their copy of this item.`)) return;
    setDeletingId(item.id);
    try {
      await apiFetch(`/api/items/${item.id}`, { method: "DELETE" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not delete the item.");
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <>
      <PageHeader
        title="Items"
        description={
          total
            ? `${total} saved ${total === 1 ? "item" : "items"}${query ? ` matching “${query}”` : ""}. Pick them on a new invoice to fill in the rate.`
            : "Save the products you sell to search them quickly and fill in rates on invoices."
        }
        actions={
          <button onClick={() => setEditing(null)} className="btn-primary">
            <MdAdd className="text-lg" /> Add item
          </button>
        }
      />

      <div className="card">
        <div className="border-b border-line p-4">
          <div className="relative sm:max-w-sm">
            <MdSearch className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-lg text-ink-subtle" />
            <input
              type="search"
              dir="auto"
              placeholder="Search items…"
              className="input pl-9"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        {error && <p className="alert-error m-4">{error}</p>}

        {items.length === 0 ? (
          <div className="px-4 py-16 text-center">
            {loading ? (
              <p className="text-ink-subtle">Loading items…</p>
            ) : query ? (
              <p className="text-ink-subtle">No items match your search.</p>
            ) : (
              <>
                <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-raised text-2xl text-ink-muted">
                  <MdInventory2 />
                </div>
                <p className="mt-4 font-medium text-ink">No items yet</p>
                <p className="mt-1 text-sm text-ink-subtle">Add the products you sell, or save them from the New invoice page as you bill.</p>
                <button onClick={() => setEditing(null)} className="btn-secondary mt-5">
                  <MdAdd className="text-lg" /> Add your first item
                </button>
              </>
            )}
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-line text-left text-xs uppercase tracking-wide text-ink-muted">
                <th className="px-4 py-3 font-semibold">
                  <span className="lbl-en">Item</span> <span lang="ur" className="ur-hint">تفصیل</span>
                </th>
                <th className="px-4 py-3 text-right font-semibold">
                  <span className="lbl-en">Rate</span> <span lang="ur" className="ur-hint">ریٹ</span>
                </th>
                <th className="w-28 px-4 py-3 text-right font-semibold">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {items.map((item) => (
                <tr key={item.id} className="transition hover:bg-raised">
                  <td className="px-4 py-3 font-medium text-ink">
                    <span dir="auto">{item.name}</span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-ink">{formatPKR(item.price)}</td>
                  <td className="px-4 py-2">
                    <div className="flex justify-end gap-1">
                      <button onClick={() => setEditing(item)} className="icon-btn" title="Edit item" aria-label={`Edit ${item.name}`}>
                        <MdEdit />
                      </button>
                      <button
                        onClick={() => remove(item)}
                        disabled={deletingId === item.id}
                        className="icon-btn hover:text-danger"
                        title="Delete item"
                        aria-label={`Delete ${item.name}`}
                      >
                        <MdDeleteOutline />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}

        {totalPages > 1 && (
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
        )}
      </div>

      {editing !== undefined && (
        <ItemFormModal
          item={editing}
          onClose={() => setEditing(undefined)}
          onSaved={() => {
            setEditing(undefined);
            load();
          }}
        />
      )}
    </>
  );
}
