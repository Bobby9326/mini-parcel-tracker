import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, listParcels } from "../api/client";
import type { Page, Parcel, ParcelStatus } from "../types";

export const PAGE_SIZE = 10;

/** Loads one page of parcels. Re-fetches when page/filter change; ignores out-of-date responses. */
export function useParcels() {
  const [page, setPage] = useState(1);
  const [status, setStatusState] = useState<ParcelStatus | null>(null);
  const [data, setData] = useState<Page<Parcel> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const controller = useRef<AbortController | null>(null);

  useEffect(() => {
    controller.current?.abort(); // a newer request supersedes the previous one
    const ctrl = new AbortController();
    controller.current = ctrl;
    setLoading(true);
    setError(null);

    listParcels({ page, pageSize: PAGE_SIZE, status, signal: ctrl.signal })
      .then((result) => {
        // The last page can disappear (e.g. after a filter change); step back instead of showing nothing.
        if (result.items.length === 0 && result.total > 0 && page > result.total_pages) {
          setPage(result.total_pages);
          return;
        }
        setData(result);
        setLoading(false);
      })
      .catch((e: unknown) => {
        if (e instanceof DOMException && e.name === "AbortError") return;
        setError(e instanceof ApiError ? e.message : "Something went wrong.");
        setLoading(false);
      });

    return () => ctrl.abort();
  }, [page, status, reloadKey]);

  const setStatus = useCallback((next: ParcelStatus | null) => {
    setStatusState(next);
    setPage(1);
  }, []);
  const reload = useCallback(() => setReloadKey((k) => k + 1), []);

  return { data, loading, error, page, setPage, status, setStatus, reload };
}
