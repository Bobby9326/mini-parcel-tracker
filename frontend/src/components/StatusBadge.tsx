import { STATUS_LABEL, type ParcelStatus } from "../types";

/** Colour + dot + text: status is never conveyed by colour alone. */
export function StatusBadge({ status }: { status: ParcelStatus }) {
  return (
    <span className="badge" data-status={status}>
      {STATUS_LABEL[status]}
    </span>
  );
}
