"use client";

import { useMemo, useState } from "react";

export interface Column<T> {
  key: string;
  header: string;
  render: (row: T) => React.ReactNode;
  searchable?: (row: T) => string;
  align?: "left" | "right";
}

interface DataTableProps<T> {
  rows: T[];
  columns: Column<T>[];
  rowKey: (row: T) => string;
  onRowClick?: (row: T) => void;
  searchPlaceholder?: string;
  filters?: { label: string; options: string[]; value: string; onChange: (v: string) => void };
}

// A reusable table with client-side search + optional single-select filter.
export function DataTable<T>({
  rows,
  columns,
  rowKey,
  onRowClick,
  searchPlaceholder = "Search…",
  filters,
}: DataTableProps<T>) {
  const [query, setQuery] = useState("");

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return rows;
    const searchables = columns.filter((c) => c.searchable);
    return rows.filter((row) =>
      searchables.some((c) => c.searchable!(row).toLowerCase().includes(q)),
    );
  }, [rows, columns, query]);

  return (
    <div className="rounded-2xl border border-surface-border bg-surface-soft">
      <div className="flex flex-wrap items-center gap-3 border-b border-surface-border p-4">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder={searchPlaceholder}
          className="w-64 rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-sm text-white outline-none focus:border-brand-500"
        />
        {filters && (
          <select
            value={filters.value}
            onChange={(e) => filters.onChange(e.target.value)}
            className="rounded-lg border border-surface-border bg-surface px-3 py-1.5 text-sm text-slate-200 outline-none focus:border-brand-500"
          >
            <option value="">{filters.label}: All</option>
            {filters.options.map((o) => (
              <option key={o} value={o}>
                {o}
              </option>
            ))}
          </select>
        )}
        <span className="ml-auto text-xs text-slate-500">{filtered.length} results</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-xs uppercase tracking-wide text-slate-500">
            <tr>
              {columns.map((c) => (
                <th key={c.key} className={`px-4 py-2 ${c.align === "right" ? "text-right" : ""}`}>
                  {c.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-surface-border">
            {filtered.map((row) => (
              <tr
                key={rowKey(row)}
                onClick={() => onRowClick?.(row)}
                className={`text-slate-300 ${onRowClick ? "cursor-pointer hover:bg-surface" : ""}`}
              >
                {columns.map((c) => (
                  <td key={c.key} className={`px-4 py-3 ${c.align === "right" ? "text-right" : ""}`}>
                    {c.render(row)}
                  </td>
                ))}
              </tr>
            ))}
            {filtered.length === 0 && (
              <tr>
                <td colSpan={columns.length} className="px-4 py-8 text-center text-slate-500">
                  No results
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
