import React from "react";
import { useDispatch } from "react-redux";
import { updateComplaint } from "../../store/complaintsSlice.js";
import { Card, SeverityBadge, PriorityBadge, StatusBadge } from "../common/ui.jsx";

const STATUS_OPTIONS = ["Pending Triage", "Under Investigation", "CAPA Assigned", "Closed"];

function Row({ label, value, mono }) {
  return (
    <div className="flex items-center justify-between py-2.5">
      <span className="text-xs font-medium uppercase tracking-wider text-muted">{label}</span>
      <span className={`text-sm text-ink ${mono ? "mono-code" : ""}`}>{value || "—"}</span>
    </div>
  );
}

export default function ComplaintDetail({ complaint }) {
  const dispatch = useDispatch();

  return (
    <Card>
      <div className="border-b border-line px-6 py-5">
        <div className="flex items-center justify-between">
          <h2 className="mono-code text-lg font-bold text-ink">{complaint.complaint_number}</h2>
          <StatusBadge value={complaint.status} />
        </div>
        <p className="mt-0.5 text-sm text-muted">{complaint.product_name}</p>
      </div>

      <div className="divide-y divide-line px-6">
        <Row label="Complaint Source" value={complaint.complaint_source} />
        <Row label="Customer" value={complaint.customer_name} />
        <Row label="Product" value={complaint.product_name} />
        <Row label="Strength / Grade" value={complaint.product_strength_grade} />
        <Row label="Batch / Lot Number" value={complaint.batch_lot_number} mono />
        <Row label="Manufacturing Date" value={complaint.manufacturing_date} />
        <Row label="Expiry Date" value={complaint.expiry_date} />
        <Row
          label="Quantity Affected"
          value={
            complaint.quantity_affected
              ? `${complaint.quantity_affected} ${complaint.quantity_unit || ""}`
              : null
          }
        />
        <Row label="Complaint Type" value={complaint.complaint_type} />
        <Row label="Complaint Date" value={complaint.complaint_date} />
      </div>

      <div className="border-t border-line px-6 py-4">
        <p className="mb-1.5 text-xs font-medium uppercase tracking-wider text-muted">
          Description
        </p>
        <p className="text-sm text-ink">{complaint.description || "—"}</p>
      </div>

      <div className="flex flex-wrap items-center gap-4 border-t border-line px-6 py-4">
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-muted">Severity</span>
          <SeverityBadge value={complaint.initial_severity} />
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium text-muted">Priority</span>
          <PriorityBadge value={complaint.priority} />
        </div>
        <div className="ml-auto flex items-center gap-2">
          <label htmlFor="status" className="text-xs font-medium text-muted">
            Status
          </label>
          <select
            id="status"
            value={complaint.status}
            onChange={(e) =>
              dispatch(updateComplaint({ id: complaint.id, changes: { status: e.target.value } }))
            }
            className="field-input !w-auto py-1.5 text-xs"
          >
            {STATUS_OPTIONS.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
      </div>
    </Card>
  );
}
