export const STATUSES = ["PENDING", "PACKED", "SHIPPED", "DELIVERED", "CANCELLED"] as const;
export type ParcelStatus = (typeof STATUSES)[number];

export interface Parcel {
  id: number;
  tracking_number: string;
  sender_name: string;
  receiver_name: string;
  destination: string;
  status: ParcelStatus;
  created_at: string;
  updated_at: string;
  /** Computed by the API from the workflow rules, so the UI never duplicates them. */
  allowed_next_statuses: ParcelStatus[];
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface NewParcel {
  tracking_number?: string;
  sender_name: string;
  receiver_name: string;
  destination: string;
}

export const STATUS_LABEL: Record<ParcelStatus, string> = {
  PENDING: "Pending",
  PACKED: "Packed",
  SHIPPED: "Shipped",
  DELIVERED: "Delivered",
  CANCELLED: "Cancelled",
};

/** The happy path, in order. CANCELLED is a side exit, not a step. */
export const FLOW: ParcelStatus[] = ["PENDING", "PACKED", "SHIPPED", "DELIVERED"];
