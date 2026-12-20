// A handful of inline SVG icons, so there is no icon library to install.
const base = { width: 16, height: 16, viewBox: "0 0 16 16", fill: "none", stroke: "currentColor", strokeWidth: 1.75, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true } as const;

export const PlusIcon = () => (
  <svg {...base}><path d="M8 3v10M3 8h10" /></svg>
);
export const CloseIcon = () => (
  <svg {...base}><path d="M4 4l8 8M12 4l-8 8" /></svg>
);
export const CheckIcon = () => (
  <svg {...base} strokeWidth={2.25}><path d="M3.5 8.5l3 3 6-7" /></svg>
);
export const Spinner = () => <span className="spinner" aria-hidden="true" />;
