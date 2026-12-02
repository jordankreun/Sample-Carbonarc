// Client-side pagination (D-26): the list is already filtered and sorted by the
// server; this only decides which slice to show.
import { useEffect, useState } from 'react';

export const PAGE_SIZES = [10, 15, 20, 25, 30, 40, 50];

// Keeps the page in range when the list shrinks (e.g. completing the last task
// on the last page) and jumps back to page 1 whenever `resetKey` changes.
export function usePaged(items, resetKey) {
  const [pageSize, setPageSize] = useState(PAGE_SIZES[0]);
  const [page, setPage] = useState(1);
  useEffect(() => setPage(1), [resetKey, pageSize]);
  const pages = Math.max(1, Math.ceil(items.length / pageSize));
  const current = Math.min(page, pages);
  const start = (current - 1) * pageSize;
  return {
    items: items.slice(start, start + pageSize),
    pager: { page: current, pages, pageSize, total: items.length, start, setPage, setPageSize },
  };
}

export default function Pager({ label, page, pages, pageSize, total, start, setPage, setPageSize }) {
  if (total <= PAGE_SIZES[0]) return null;
  const end = Math.min(start + pageSize, total);
  return (
    <nav className="pager" aria-label={`${label} pages`}>
      <button onClick={() => setPage(page - 1)} disabled={page <= 1} aria-label="Previous page">‹ Prev</button>
      <span>{start + 1}–{end} of {total}</span>
      <button onClick={() => setPage(page + 1)} disabled={page >= pages} aria-label="Next page">Next ›</button>
      <label>
        Per page{' '}
        <select value={pageSize} onChange={(e) => setPageSize(Number(e.target.value))}>
          {PAGE_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
        </select>
      </label>
    </nav>
  );
}
