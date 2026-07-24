import React, { useEffect } from "react";
import { useParams, Link } from "react-router-dom";
import { useDispatch, useSelector } from "react-redux";
import { ArrowLeft } from "lucide-react";
import { fetchComplaintById, clearSelected } from "../store/complaintsSlice.js";
import ComplaintDetail from "../components/detail/ComplaintDetail.jsx";
import AIInsights from "../components/detail/AIInsights.jsx";

export default function ComplaintDetailPage() {
  const { id } = useParams();
  const dispatch = useDispatch();
  const complaint = useSelector((s) => s.complaints.selected);
  const status = useSelector((s) => s.complaints.selectedStatus);

  useEffect(() => {
    dispatch(fetchComplaintById(id));
    return () => dispatch(clearSelected());
  }, [dispatch, id]);

  return (
    <div className="mx-auto max-w-7xl px-6 py-8">
      <Link to="/dashboard" className="mb-4 inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft size={15} /> Back to Dashboard
      </Link>

      {status === "loading" && <p className="text-sm text-muted">Loading complaint...</p>}
      {status === "failed" && <p className="text-sm text-severity-critical">Complaint not found.</p>}

      {complaint && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <ComplaintDetail complaint={complaint} />
          <AIInsights complaint={complaint} />
        </div>
      )}
    </div>
  );
}
