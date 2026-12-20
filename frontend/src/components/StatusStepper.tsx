import { FLOW, STATUS_LABEL, type ParcelStatus } from "../types";
import { CheckIcon } from "./Icons";

/** Shows where a parcel is on the happy path: done / current / upcoming. */
export function StatusStepper({ status }: { status: ParcelStatus }) {
  const current = FLOW.indexOf(status);
  return (
    <ol className="stepper" aria-label="Parcel progress">
      {FLOW.map((step, i) => {
        // DELIVERED is the end of the path, so it renders as done rather than "in progress".
        const state = i < current || status === "DELIVERED" ? "done" : i === current ? "current" : "todo";
        return (
          <li key={step} className="step" data-state={state} aria-current={state === "current" ? "step" : undefined}>
            <span className="step-dot">{state === "done" && <CheckIcon />}</span>
            <span className="step-label">{STATUS_LABEL[step]}</span>
          </li>
        );
      })}
    </ol>
  );
}
