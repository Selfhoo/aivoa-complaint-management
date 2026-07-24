import React from "react";

const SEVERITY_STYLES = {
  Critical: "bg-severity-criticalSoft text-severity-critical border-severity-critical/30",
  Major: "bg-severity-majorSoft text-severity-major border-severity-major/30",
  Minor: "bg-severity-minorSoft text-severity-minor border-severity-minor/30",
};

const PRIORITY_STYLES = {
  High: "bg-severity-criticalSoft text-severity-critical border-severity-critical/30",
  Medium: "bg-severity-majorSoft text-severity-major border-severity-major/30",
  Low: "bg-severity-minorSoft text-severity-minor border-severity-minor/30",
};

const STATUS_STYLES = {
  "Pending Triage": "bg-status-pendingSoft text-status-pending border-status-pending/30",
  "Under Investigation": "bg-status-investigationSoft text-status-investigation border-status-investigation/30",
  "CAPA Assigned": "bg-status-capaSoft text-status-capa border-status-capa/30",
  Closed: "bg-status-closedSoft text-status-closed border-status-closed/30",
};

function Pill({ children, className = "" }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${className}`}
    >
      {children}
    </span>
  );
}

export function SeverityBadge({ value }) {
  if (!value) return <Pill className="border-line bg-paper text-muted">Unclassified</Pill>;
  return <Pill className={SEVERITY_STYLES[value] || "border-line bg-paper text-muted"}>{value}</Pill>;
}

export function PriorityBadge({ value }) {
  if (!value) return <Pill className="border-line bg-paper text-muted">Unset</Pill>;
  return <Pill className={PRIORITY_STYLES[value] || "border-line bg-paper text-muted"}>{value}</Pill>;
}

export function StatusBadge({ value }) {
  return <Pill className={STATUS_STYLES[value] || "border-line bg-paper text-muted"}>{value}</Pill>;
}

export function ProgressBar({ value }) {
  const pct = Math.min(100, Math.max(0, value));
  return (
    <div className="h-1.5 w-full overflow-hidden rounded-full bg-line">
      <div
        className="h-full rounded-full bg-primary transition-all duration-300 ease-out"
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}

export function Card({ children, className = "" }) {
  return <div className={`card ${className}`}>{children}</div>;
}

export function TraceTick() {
  return (
    <span className="trace-tick" aria-hidden="true">
      <span />
    </span>
  );
}

export function EmptyState({ title, description }) {
  return (
    <div className="flex flex-col items-center justify-center rounded-xl2 border border-dashed border-line px-6 py-12 text-center">
      <p className="text-sm font-semibold text-ink">{title}</p>
      {description && <p className="mt-1 max-w-sm text-sm text-muted">{description}</p>}
    </div>
  );
}
