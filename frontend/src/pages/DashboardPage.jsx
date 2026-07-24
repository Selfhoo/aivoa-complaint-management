import React, { useMemo } from "react";
import { useSelector } from "react-redux";
import ComplaintList from "../components/dashboard/ComplaintList.jsx";
import { Card } from "../components/common/ui.jsx";

function StatCard({ label, value, accent }) {
  return (
    <Card className="px-5 py-4">
      <p className="text-xs font-medium uppercase tracking-wider text-muted">{label}</p>
      <p className={`mt-1.5 text-2xl font-bold ${accent || "text-ink"}`}>{value}</p>
    </Card>
  );
}

export default function DashboardPage() {
  const items = useSelector((s) => s.complaints.items);

  const stats = useMemo(() => {
    const critical = items.filter((c) => c.initial_severity === "Critical").length;
    const pending = items.filter((c) => c.status === "Pending Triage").length;
    const investigating = items.filter((c) => c.status === "Under Investigation").length;
    return { total: items.length, critical, pending, investigating };
  }, [items]);

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-6 py-8">
      <div>
        <h1 className="text-xl font-bold text-ink">Complaints Dashboard</h1>
        <p className="mt-0.5 text-sm text-muted">
          All logged customer complaints across API &amp; FDF products.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatCard label="Total Complaints" value={stats.total} />
        <StatCard label="Critical Severity" value={stats.critical} accent="text-severity-critical" />
        <StatCard label="Pending Triage" value={stats.pending} accent="text-status-pending" />
        <StatCard label="Under Investigation" value={stats.investigating} accent="text-status-investigation" />
      </div>

      <ComplaintList />
    </div>
  );
}
