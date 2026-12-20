import type { NewParcel, Page, Parcel, ParcelStatus } from "../types";

export class ApiError extends Error {
  status: number;
  code: string;
  fieldErrors: Record<string, string>;

  constructor(status: number, code: string, message: string, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.fieldErrors = fieldErrors;
  }
}

const BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(BASE + path, {
      ...init,
      headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Can't reach the server. Check your connection and try again.");
  }

  if (!res.ok) {
    let body: { detail?: string; code?: string; errors?: { field: string; message: string }[] } = {};
    try {
      body = await res.json();
    } catch {
      /* non-JSON error (e.g. a proxy error page) */
    }
    const fieldErrors: Record<string, string> = {};
    for (const e of body.errors ?? []) if (e.field) fieldErrors[e.field] = e.message;
    throw new ApiError(
      res.status,
      body.code ?? "UNKNOWN_ERROR",
      body.detail ?? `Request failed (${res.status}).`,
      fieldErrors,
    );
  }
  return res.json() as Promise<T>;
}

export function listParcels(opts: {
  page: number;
  pageSize: number;
  status: ParcelStatus | null;
  signal?: AbortSignal;
}): Promise<Page<Parcel>> {
  const q = new URLSearchParams({ page: String(opts.page), page_size: String(opts.pageSize) });
  if (opts.status) q.set("status", opts.status);
  return request(`/parcels?${q}`, { signal: opts.signal });
}

export const getParcel = (id: number): Promise<Parcel> => request(`/parcels/${id}`);

export const createParcel = (body: NewParcel): Promise<Parcel> =>
  request("/parcels", { method: "POST", body: JSON.stringify(body) });

export const updateParcelStatus = (id: number, status: ParcelStatus): Promise<Parcel> =>
  request(`/parcels/${id}/status`, { method: "PATCH", body: JSON.stringify({ status }) });
