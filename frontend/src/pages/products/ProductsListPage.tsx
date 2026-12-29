import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../../lib/apiClient";
import { useFetch } from "../../lib/useFetch";
import type { Product, ProductCategory, ProductDeleteResult } from "../../lib/types";
import { Loading, EmptyState, ErrorState } from "../../components/States";
import { StatusBadge } from "../../components/StatusBadge";
import { useSortableTable } from "../../lib/useSortableTable";

export function ProductsListPage() {
  const [search, setSearch] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [deleting, setDeleting] = useState(false);
  const [outcome, setOutcome] = useState<{ deleted: number; blocked: [string, string][] } | null>(
    null
  );
  const [deleteError, setDeleteError] = useState<string | null>(null);

  const categories = useFetch(() => api.get<ProductCategory[]>("/product-categories"), []);
  const products = useFetch(
    () =>
      api.get<Product[]>(
        `/products?${new URLSearchParams({
          ...(search ? { search } : {}),
          ...(categoryId ? { category_id: categoryId } : {}),
        }).toString()}`
      ),
    [search, categoryId]
  );

  const { sorted, toggleSort, indicator } = useSortableTable(products.data, [
    { key: "name", accessor: (p) => p.name },
    { key: "category_name", accessor: (p) => p.category_name },
    { key: "subtype_name", accessor: (p) => p.subtype_name },
    { key: "material", accessor: (p) => p.material },
    { key: "color", accessor: (p) => p.color },
    { key: "status", accessor: (p) => p.status },
  ]);

  const visibleIds = useMemo(() => (sorted ?? []).map((p) => p.id), [sorted]);

  // Changing the search or category changes what "select all" means, so a
  // selection carried across filters could delete rows that scrolled out of
  // view. Dropping it is the safe reading of an ambiguous intent.
  useEffect(() => {
    setSelected(new Set());
    setOutcome(null);
    setDeleteError(null);
  }, [search, categoryId]);

  const nameById = useMemo(() => {
    const map = new Map<string, string>();
    for (const product of products.data ?? []) map.set(product.id, product.name);
    return map;
  }, [products.data]);

  const allVisibleSelected = visibleIds.length > 0 && visibleIds.every((id) => selected.has(id));
  const someVisibleSelected = visibleIds.some((id) => selected.has(id));

  const headerCheckbox = useRef<HTMLInputElement>(null);
  useEffect(() => {
    // "Some but not all" has no HTML attribute — it can only be set in script.
    if (headerCheckbox.current) {
      headerCheckbox.current.indeterminate = someVisibleSelected && !allVisibleSelected;
    }
  }, [someVisibleSelected, allVisibleSelected]);

  function toggleOne(id: string) {
    setSelected((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleAllVisible() {
    setSelected(allVisibleSelected ? new Set() : new Set(visibleIds));
  }

  async function deleteSelected() {
    const ids = [...selected];
    const summary =
      ids.length === 1
        ? `"${nameById.get(ids[0]) ?? "this product"}"`
        : `${ids.length} products`;
    if (
      !window.confirm(
        `Permanently delete ${summary}, along with any stock and photos recorded against ` +
          `them? This can't be undone. Anything referenced by an order, receipt, sale, ` +
          `piece or listing will be kept and listed back to you.`
      )
    ) {
      return;
    }

    setDeleting(true);
    setDeleteError(null);
    setOutcome(null);
    try {
      const result = await api.post<ProductDeleteResult>("/products/delete", { product_ids: ids });
      setOutcome({
        deleted: result.deleted.length,
        blocked: Object.entries(result.blocked),
      });
      // Keep only the ones that survived, so the reasons stay actionable and
      // a second click doesn't retry what already worked.
      setSelected(new Set(Object.keys(result.blocked)));
      products.reload();
    } catch (err) {
      setDeleteError(err instanceof Error ? err.message : String(err));
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <h1>Products</h1>
        <Link className="btn-primary" to="/products/new">
          + New Product
        </Link>
      </div>

      <div className="filter-bar">
        <input placeholder="Search products..." value={search} onChange={(e) => setSearch(e.target.value)} />
        <select value={categoryId} onChange={(e) => setCategoryId(e.target.value)}>
          <option value="">All categories</option>
          {categories.data?.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </select>
      </div>

      {selected.size > 0 && (
        <div className="selection-bar">
          <span>
            {selected.size} selected
            {selected.size < (products.data?.length ?? 0) && visibleIds.length > 0 && (
              <>
                {" "}
                of {visibleIds.length}
              </>
            )}
          </span>
          <button className="btn-danger" onClick={deleteSelected} disabled={deleting}>
            {deleting ? "Deleting…" : `Delete ${selected.size === 1 ? "product" : "products"}`}
          </button>
          <button className="btn-secondary" onClick={() => setSelected(new Set())} disabled={deleting}>
            Clear selection
          </button>
        </div>
      )}

      {deleteError && <ErrorState message={deleteError} />}

      {outcome && (
        <div className="stack-sm">
          {outcome.deleted > 0 && (
            <div className="alert alert-success">
              Deleted {outcome.deleted} {outcome.deleted === 1 ? "product" : "products"}.
            </div>
          )}
          {outcome.blocked.length > 0 && (
            <div className="alert alert-warn">
              <strong>
                {outcome.blocked.length} {outcome.blocked.length === 1 ? "product was" : "products were"} kept:
              </strong>
              <ul className="reason-list">
                {outcome.blocked.map(([id, reason]) => (
                  <li key={id}>
                    <strong>{nameById.get(id) ?? "This product"}</strong> — {reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}

      {products.loading && <Loading />}
      {products.error && <ErrorState message={products.error} />}
      {products.data && products.data.length === 0 && <EmptyState label="No products yet." />}
      {sorted && sorted.length > 0 && (
        <table className="data-table">
          <thead>
            <tr>
              <th className="select-cell">
                <label className="select-hit">
                  <input
                    ref={headerCheckbox}
                    type="checkbox"
                    checked={allVisibleSelected}
                    onChange={toggleAllVisible}
                    aria-label="Select all products"
                  />
                </label>
              </th>
              <th className="sortable" onClick={() => toggleSort("name")}>
                Name{indicator("name")}
              </th>
              <th className="sortable" onClick={() => toggleSort("category_name")}>
                Category{indicator("category_name")}
              </th>
              <th className="sortable" onClick={() => toggleSort("subtype_name")}>
                Subtype{indicator("subtype_name")}
              </th>
              <th className="sortable" onClick={() => toggleSort("material")}>
                Material{indicator("material")}
              </th>
              <th className="sortable" onClick={() => toggleSort("color")}>
                Color{indicator("color")}
              </th>
              <th className="sortable" onClick={() => toggleSort("status")}>
                Status{indicator("status")}
              </th>
            </tr>
          </thead>
          <tbody>
            {sorted.map((p) => (
              <tr key={p.id} className={selected.has(p.id) ? "row-selected" : undefined}>
                <td className="select-cell">
                  <label className="select-hit">
                    <input
                      type="checkbox"
                      checked={selected.has(p.id)}
                      onChange={() => toggleOne(p.id)}
                      aria-label={`Select ${p.name}`}
                    />
                  </label>
                </td>
                <td>
                  <Link to={`/products/${p.id}`}>{p.name}</Link>
                </td>
                <td>{p.category_name ?? "—"}</td>
                <td>{p.subtype_name ?? "—"}</td>
                <td>{p.material ?? "—"}</td>
                <td>{p.color ?? "—"}</td>
                <td>
                  <StatusBadge status={p.status} />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
