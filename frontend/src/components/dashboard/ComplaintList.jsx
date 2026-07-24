import React, { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import { Link } from "react-router-dom";
import { fetchComplaints } from "../../store/complaintsSlice.js";
import { SeverityBadge, PriorityBadge, StatusBadge, EmptyState, Card } from "../common/ui.jsx";

export default function ComplaintList() {
  const dispatch = useDispatch();
  const items = useSelector((s) => s.complaints.items);
  const status = useSelector((s) => s.complaints.listStatus);

  useEffect(() => {
    dispatch(fetchComplaints());
  }, [dispatch]);

  if (status === "loading" && items.length === 0) {
    return <p className="px-1 text-sm text-muted">Loading complaints...</p>;
  }

  if (status === "succeeded" && items.length === 0) {
    return (
      <EmptyState
        title="No complaints logged yet"
        description="Complaints you save from the intake screen will show up here."
      />
    );
  }

  return (
    <Card className="overflow-hidden">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-line bg-paper text-xs uppercase tracking-wider text-muted">
          <tr>
            <th className="px-5 py-3 font-semibold">Complaint #</th>
            <th className="px-5 py-3 font-semibold">Product</th>
            <th className="px-5 py-3 font-semibold">Batch / Lot</th>
            <th className="px-5 py-3 font-semibold">Severity</th>
            <th className="px-5 py-3 font-semibold">Priority</th>
            <th className="px-5 py-3 font-semibold">Status</th>
            <th className="px-5 py-3 font-semibold">Date</th>
          </tr>
        </thead>
        <tbody>
          {items.map((c) => (
            <tr key={c.id} className="border-b border-line last:border-0 hover:bg-paper/60">
              <td className="px-5 py-3">
                <Link
                  to={`/complaints/${c.id}`}
                  className="mono-code font-medium text-primary hover:underline"
                >
                  {c.complaint_number}
                </Link>
              </td>
              <td className="px-5 py-3 text-ink">{c.product_name || "—"}</td>
              <td className="px-5 py-3 mono-code text-muted">{c.batch_lot_number || "—"}</td>
              <td className="px-5 py-3">
                <SeverityBadge value={c.initial_severity} />
              </td>
              <td className="px-5 py-3">
                <PriorityBadge value={c.priority} />
              </td>
              <td className="px-5 py-3">
                <StatusBadge value={c.status} />
              </td>
              <td className="px-5 py-3 text-muted">{c.complaint_date || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </Card>
  );
}
