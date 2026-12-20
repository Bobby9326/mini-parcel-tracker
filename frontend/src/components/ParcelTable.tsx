import type { Page, Parcel } from "../types";
import { StatusBadge } from "./StatusBadge";

interface Props {
  data: Page<Parcel> | null;
  loading: boolean;
  error: string | null;
  filtered: boolean;
  filterLabel: string;
  onRetry: () => void;
  onSelect: (parcel: Parcel) => void;
  onCreate: () => void;
  onClearFilter: () => void;
}

const dateFormat = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
export const formatDate = (iso: string) => dateFormat.format(new Date(iso));

const COLUMNS = ["Tracking number", "Sender", "Receiver", "Destination", "Status", "Updated"];

export function ParcelTable({ data, loading, error, filtered, filterLabel, onRetry, onSelect, onCreate, onClearFilter }: Props) {
  if (error) {
    return (
      <div className="state" role="alert">
        <p className="state-title">Couldn't load parcels</p>
        <p className="state-text">{error}</p>
        <button type="button" className="btn btn-secondary" onClick={onRetry}>Try again</button>
      </div>
    );
  }

  if (!loading && data && data.items.length === 0) {
    return filtered ? (
      <div className="state">
        <p className="state-title">No {filterLabel.toLowerCase()} parcels</p>
        <p className="state-text">Nothing matches this filter right now.</p>
        <button type="button" className="btn btn-secondary" onClick={onClearFilter}>Clear filter</button>
      </div>
    ) : (
      <div className="state">
        <p className="state-title">No parcels yet</p>
        <p className="state-text">Create your first parcel to start tracking it.</p>
        <button type="button" className="btn btn-primary" onClick={onCreate}>Create parcel</button>
      </div>
    );
  }

  return (
    <div className="table-wrap" aria-busy={loading}>
      <table className={loading && data ? "is-loading" : undefined}>
        <thead>
          <tr>
            {COLUMNS.map((c) => (
              <th key={c} scope="col">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {!data
            ? Array.from({ length: 6 }, (_, i) => (
                <tr key={i} aria-hidden="true">
                  {COLUMNS.map((c) => (
                    <td key={c}><span className="skeleton" /></td>
                  ))}
                </tr>
              ))
            : data.items.map((p) => (
                <tr key={p.id} className="row" onClick={() => onSelect(p)}>
                  <td className="nowrap">
                    <button type="button" className="link-btn mono" onClick={(e) => { e.stopPropagation(); onSelect(p); }}>
                      {p.tracking_number}
                    </button>
                  </td>
                  <td>{p.sender_name}</td>
                  <td>{p.receiver_name}</td>
                  <td className="truncate" title={p.destination}>{p.destination}</td>
                  <td className="nowrap"><StatusBadge status={p.status} /></td>
                  <td className="nowrap muted">{formatDate(p.updated_at)}</td>
                </tr>
              ))}
        </tbody>
      </table>
    </div>
  );
}
