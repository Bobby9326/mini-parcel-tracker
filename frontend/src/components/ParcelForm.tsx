import { useState, type FormEvent } from "react";
import { ApiError, createParcel } from "../api/client";
import type { Parcel } from "../types";
import { Spinner } from "./Icons";
import { Modal } from "./Modal";

type Field = "tracking_number" | "sender_name" | "receiver_name" | "destination";
type Errors = Partial<Record<Field, string>>;

const TRACKING_RE = /^[A-Za-z0-9_-]{1,64}$/;

export function ParcelForm({ onClose, onCreated }: { onClose: () => void; onCreated: (p: Parcel) => void }) {
  const [values, setValues] = useState<Record<Field, string>>({
    tracking_number: "",
    sender_name: "",
    receiver_name: "",
    destination: "",
  });
  const [errors, setErrors] = useState<Errors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const set = (field: Field) => (e: { target: { value: string } }) => {
    setValues((v) => ({ ...v, [field]: e.target.value }));
    if (errors[field]) setErrors((er) => ({ ...er, [field]: undefined }));
  };

  function validate(): Errors {
    const e: Errors = {};
    const tracking = values.tracking_number.trim();
    if (tracking && !TRACKING_RE.test(tracking)) e.tracking_number = "Use letters, digits, '-' or '_' only (max 64 characters).";
    if (!values.sender_name.trim()) e.sender_name = "Enter the sender's name.";
    if (!values.receiver_name.trim()) e.receiver_name = "Enter the receiver's name.";
    if (!values.destination.trim()) e.destination = "Enter the destination address.";
    return e;
  }

  async function onSubmit(ev: FormEvent) {
    ev.preventDefault();
    const clientErrors = validate();
    setErrors(clientErrors);
    setFormError(null);
    if (Object.keys(clientErrors).length > 0) return;

    setSubmitting(true);
    try {
      const parcel = await createParcel({
        tracking_number: values.tracking_number.trim() || undefined,
        sender_name: values.sender_name.trim(),
        receiver_name: values.receiver_name.trim(),
        destination: values.destination.trim(),
      });
      onCreated(parcel);
    } catch (e) {
      if (e instanceof ApiError && e.code === "DUPLICATE_TRACKING_NUMBER") {
        setErrors({ tracking_number: e.message });
      } else if (e instanceof ApiError && Object.keys(e.fieldErrors).length > 0) {
        setErrors(e.fieldErrors as Errors);
      } else {
        setFormError(e instanceof ApiError ? e.message : "Something went wrong. Please try again.");
      }
      setSubmitting(false);
    }
  }

  const field = (name: Field, label: string, props: { hint?: string; textarea?: boolean; autoFocus?: boolean; mono?: boolean; placeholder?: string }) => {
    const err = errors[name];
    const describedBy = err ? `${name}-error` : props.hint ? `${name}-hint` : undefined;
    const common = {
      id: name,
      value: values[name],
      onChange: set(name),
      "aria-invalid": err ? true : undefined,
      "aria-describedby": describedBy,
      autoFocus: props.autoFocus,
      placeholder: props.placeholder,
      className: props.mono ? "mono" : undefined,
    };
    return (
      <div className="field">
        <label htmlFor={name}>{label}</label>
        {props.textarea ? <textarea rows={3} {...common} /> : <input type="text" autoComplete="off" {...common} />}
        {err ? <p className="field-error" id={`${name}-error`}>{err}</p> : props.hint ? <p className="field-hint" id={`${name}-hint`}>{props.hint}</p> : null}
      </div>
    );
  };

  return (
    <Modal title="New parcel" onClose={onClose}>
      <form onSubmit={onSubmit} noValidate>
        {formError && <p className="form-error" role="alert">{formError}</p>}
        {field("tracking_number", "Tracking number (optional)", { hint: "Leave blank to generate one.", mono: true, placeholder: "e.g. TH123456789" })}
        {field("sender_name", "Sender", { autoFocus: true })}
        {field("receiver_name", "Receiver", {})}
        {field("destination", "Destination", { textarea: true })}
        <div className="panel-footer">
          <button type="button" className="btn btn-secondary" onClick={onClose} disabled={submitting}>Cancel</button>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting && <Spinner />}
            {submitting ? "Creating…" : "Create parcel"}
          </button>
        </div>
      </form>
    </Modal>
  );
}
