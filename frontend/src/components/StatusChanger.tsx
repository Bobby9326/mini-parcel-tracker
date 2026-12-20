import { useEffect, useState } from "react";
import { STATUS_LABEL, type Parcel, type ParcelStatus } from "../types";
import { Spinner } from "./Icons";

interface Props {
  parcel: Parcel;
  busy: boolean;
  onChange: (status: ParcelStatus) => void;
}

/** Offers only what the API says is allowed: one "next step" button, plus Cancel while it's possible. */
export function StatusChanger({ parcel, busy, onChange }: Props) {
  const [confirmingCancel, setConfirmingCancel] = useState(false);
  useEffect(() => setConfirmingCancel(false), [parcel.status]);

  const allowed = parcel.allowed_next_statuses;
  const next = allowed.find((s) => s !== "CANCELLED");
  const canCancel = allowed.includes("CANCELLED");

  if (allowed.length === 0) {
    return (
      <p className="final-note">
        This parcel is {parcel.status === "CANCELLED" ? "cancelled" : "delivered"}. Its status is final and can't be changed.
      </p>
    );
  }

  return (
    <div className="changer">
      {next && (
        <button type="button" className="btn btn-primary" disabled={busy} onClick={() => onChange(next)}>
          {busy && !confirmingCancel && <Spinner />}
          Mark as {STATUS_LABEL[next].toLowerCase()}
        </button>
      )}

      {canCancel &&
        (confirmingCancel ? (
          <div className="confirm" role="group" aria-label="Confirm cancellation">
            <p>Cancel this parcel? This can't be undone.</p>
            <div className="confirm-actions">
              <button type="button" className="btn btn-secondary" disabled={busy} onClick={() => setConfirmingCancel(false)}>
                Keep parcel
              </button>
              <button type="button" className="btn btn-danger" disabled={busy} onClick={() => onChange("CANCELLED")}>
                {busy && <Spinner />}
                Cancel parcel
              </button>
            </div>
          </div>
        ) : (
          <button type="button" className="btn btn-danger-ghost" disabled={busy} onClick={() => setConfirmingCancel(true)}>
            Cancel parcel
          </button>
        ))}
    </div>
  );
}
