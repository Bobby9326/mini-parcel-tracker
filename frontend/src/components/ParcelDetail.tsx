import { useCallback, useEffect, useState } from "react";
import { ApiError, getParcel, updateParcelStatus } from "../api/client";
import { STATUS_LABEL, type Parcel, type ParcelStatus } from "../types";
import { Modal } from "./Modal";
import { formatDate } from "./ParcelTable";
import { StatusBadge } from "./StatusBadge";
import { StatusChanger } from "./StatusChanger";
import { StatusStepper } from "./StatusStepper";
import type { ToastKind } from "./Toast";

interface Props {
  parcelId: number;
  onClose: () => void;
  onChanged: () => void;
  notify: (kind: ToastKind, message: string) => void;
}

export function ParcelDetail({ parcelId, onClose, onChanged, notify }: Props) {
  const [parcel, setParcel] = useState<Parcel | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(() => {
    setError(null);
    getParcel(parcelId)
      .then(setParcel)
      .catch((e: unknown) => setError(e instanceof ApiError ? e.message : "Something went wrong."));
  }, [parcelId]);

  useEffect(load, [load]);

  async function changeStatus(status: ParcelStatus) {
    setBusy(true);
    try {
      const updated = await updateParcelStatus(parcelId, status);
      setParcel(updated);
      notify("success", status === "CANCELLED" ? "Parcel cancelled." : `Parcel marked as ${STATUS_LABEL[status].toLowerCase()}.`);
      onChanged();
    } catch (e) {
      notify("error", e instanceof ApiError ? e.message : "Couldn't update the status. Please try again.");
      if (e instanceof ApiError && e.status === 409) load(); // someone else changed it: show the current state
    } finally {
      setBusy(false);
    }
  }

  return (
    <Modal variant="drawer" onClose={onClose} title={parcel ? <span className="mono">{parcel.tracking_number}</span> : "Parcel"}>
      {error ? (
        <div className="state" role="alert">
          <p className="state-title">Couldn't load this parcel</p>
          <p className="state-text">{error}</p>
          <button type="button" className="btn btn-secondary" onClick={load}>Try again</button>
        </div>
      ) : !parcel ? (
        <div aria-busy="true" className="detail-skeleton">
          <span className="skeleton" /><span className="skeleton" /><span className="skeleton" />
        </div>
      ) : (
        <div className="detail">
          <StatusBadge status={parcel.status} />

          <dl className="facts">
            <dt>Sender</dt><dd>{parcel.sender_name}</dd>
            <dt>Receiver</dt><dd>{parcel.receiver_name}</dd>
            <dt>Destination</dt><dd>{parcel.destination}</dd>
            <dt>Created</dt><dd>{formatDate(parcel.created_at)}</dd>
            <dt>Updated</dt><dd>{formatDate(parcel.updated_at)}</dd>
          </dl>

          <section aria-labelledby="status-heading" className="status-section">
            <h3 id="status-heading">Status</h3>
            {parcel.status !== "CANCELLED" && <StatusStepper status={parcel.status} />}
            <StatusChanger parcel={parcel} busy={busy} onChange={changeStatus} />
          </section>
        </div>
      )}
    </Modal>
  );
}
