import { useState } from "react";
import { ParcelDetail } from "./components/ParcelDetail";
import { ParcelForm } from "./components/ParcelForm";
import { ParcelTable } from "./components/ParcelTable";
import { PlusIcon } from "./components/Icons";
import { ToastHost, useToasts } from "./components/Toast";
import { PAGE_SIZE, useParcels } from "./hooks/useParcels";
import { STATUSES, STATUS_LABEL } from "./types";

export default function App() {
  const { data, loading, error, page, setPage, status, setStatus, reload } = useParcels();
  const { toasts, notify, dismiss } = useToasts();
  const [creating, setCreating] = useState(false);
  const [selectedId, setSelectedId] = useState<number | null>(null);

  const from = data && data.items.length > 0 ? (page - 1) * PAGE_SIZE + 1 : 0;
  const to = data ? from + data.items.length - (from ? 1 : 0) : 0;

  return (
    <div className="app">
      <header className="app-header">
        <h1>Parcel Tracker</h1>
        <button type="button" className="btn btn-primary" onClick={() => setCreating(true)}>
          <PlusIcon /> New parcel
        </button>
      </header>

      <div className="segmented" role="group" aria-label="Filter by status">
        {[null, ...STATUSES].map((s) => (
          <button key={s ?? "all"} type="button" aria-pressed={status === s} onClick={() => setStatus(s)}>
            {s ? STATUS_LABEL[s] : "All"}
          </button>
        ))}
      </div>

      <main>
        <ParcelTable
          data={data}
          loading={loading}
          error={error}
          filtered={status !== null}
          filterLabel={status ? STATUS_LABEL[status] : ""}
          onRetry={reload}
          onSelect={(p) => setSelectedId(p.id)}
          onCreate={() => setCreating(true)}
          onClearFilter={() => setStatus(null)}
        />

        {data && data.total > 0 && !error && (
          <nav className="pagination" aria-label="Pagination">
            <span className="muted">
              {from}–{to} of {data.total}
            </span>
            <div className="pagination-controls">
              <span className="muted">Page {data.page} of {data.total_pages}</span>
              <button type="button" className="btn btn-secondary" disabled={page <= 1 || loading} onClick={() => setPage(page - 1)}>
                Previous
              </button>
              <button type="button" className="btn btn-secondary" disabled={page >= data.total_pages || loading} onClick={() => setPage(page + 1)}>
                Next
              </button>
            </div>
          </nav>
        )}
      </main>

      {creating && (
        <ParcelForm
          onClose={() => setCreating(false)}
          onCreated={(p) => {
            setCreating(false);
            notify("success", `Parcel created: ${p.tracking_number}`);
            if (status !== null || page !== 1) {
              setStatus(null); // new parcels are PENDING and newest: jump to where it shows
            } else {
              reload();
            }
          }}
        />
      )}

      {selectedId !== null && (
        <ParcelDetail parcelId={selectedId} onClose={() => setSelectedId(null)} onChanged={reload} notify={notify} />
      )}

      <ToastHost toasts={toasts} onDismiss={dismiss} />
    </div>
  );
}
