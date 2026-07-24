import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { Copy, Search, Wrench, FileText, Sparkles } from "lucide-react";
import { runAnalysis } from "../../store/complaintsSlice.js";
import { Card, EmptyState } from "../common/ui.jsx";

function InsightSection({ icon: Icon, title, children }) {
  return (
    <div className="border-b border-line px-6 py-5 last:border-0">
      <div className="mb-3 flex items-center gap-2">
        <Icon size={15} className="text-primary" />
        <h3 className="text-sm font-bold text-ink">{title}</h3>
      </div>
      {children}
    </div>
  );
}

export default function AIInsights({ complaint }) {
  const dispatch = useDispatch();
  const analyzeStatus = useSelector((s) => s.complaints.analyzeStatus);

  const hasBeenAnalyzed = Boolean(complaint.analyzed_at);
  const duplicates = complaint.duplicate_matches || [];
  const rootCauses = complaint.root_cause_suggestions || [];
  const capa = complaint.capa_recommendations || {};

  return (
    <Card>
      <div className="flex items-center justify-between border-b border-line px-6 py-5">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-primary" />
          <h2 className="text-base font-bold text-ink">AI Investigation Insights</h2>
        </div>
        <button
          type="button"
          className="btn-primary"
          disabled={analyzeStatus === "loading"}
          onClick={() => dispatch(runAnalysis(complaint.id))}
        >
          {analyzeStatus === "loading"
            ? "Analyzing..."
            : hasBeenAnalyzed
            ? "Re-run Analysis"
            : "Run AI Analysis"}
        </button>
      </div>

      {!hasBeenAnalyzed && analyzeStatus !== "loading" && (
        <div className="px-6 py-8">
          <EmptyState
            title="No AI analysis yet"
            description="Run the analysis pipeline to check for duplicate complaints, suggest a probable root cause, recommend CAPA actions, and generate a summary."
          />
        </div>
      )}

      {analyzeStatus === "loading" && (
        <p className="px-6 py-8 text-center text-sm text-muted">
          Running duplicate check, root cause analysis, CAPA recommendation, and summary...
        </p>
      )}

      {hasBeenAnalyzed && analyzeStatus !== "loading" && (
        <>
          <InsightSection icon={Copy} title="Duplicate Complaint Detection">
            {duplicates.length === 0 ? (
              <p className="text-sm text-muted">No related complaints found.</p>
            ) : (
              <ul className="space-y-2">
                {duplicates.map((d, i) => (
                  <li key={i} className="rounded-lg border border-line bg-paper px-3 py-2 text-sm">
                    <div className="flex items-center justify-between">
                      <span className="mono-code font-medium text-primary">
                        {d.complaint_number}
                      </span>
                      <span className="text-xs font-semibold text-status-pending">
                        {d.confidence} confidence
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-muted">{d.reason}</p>
                  </li>
                ))}
              </ul>
            )}
          </InsightSection>

          <InsightSection icon={Search} title="Root Cause Recommendation">
            {rootCauses.length === 0 ? (
              <p className="text-sm text-muted">No root cause suggestions available.</p>
            ) : (
              <ul className="space-y-2">
                {rootCauses.map((rc, i) => (
                  <li key={i} className="flex gap-2.5">
                    <span className="trace-tick mt-0.5 flex-none" />
                    <div>
                      <p className="text-sm font-medium text-ink">
                        {rc.category}{" "}
                        <span className="text-xs font-normal text-muted">({rc.confidence})</span>
                      </p>
                      <p className="text-xs text-muted">{rc.reasoning}</p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </InsightSection>

          <InsightSection icon={Wrench} title="CAPA Recommendation">
            {!capa.corrective_actions ? (
              <p className="text-sm text-muted">No CAPA recommendation available.</p>
            ) : (
              <div className="space-y-3 text-sm">
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted">
                    Corrective Actions
                  </p>
                  <ul className="mt-1 space-y-1">
                    {capa.corrective_actions.map((a, i) => (
                      <li key={i} className="flex gap-2">
                        <span className="trace-tick mt-0.5 flex-none" />
                        {a}
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase tracking-wider text-muted">
                    Preventive Actions
                  </p>
                  <ul className="mt-1 space-y-1">
                    {capa.preventive_actions?.map((a, i) => (
                      <li key={i} className="flex gap-2">
                        <span className="trace-tick mt-0.5 flex-none" />
                        {a}
                      </li>
                    ))}
                  </ul>
                </div>
                {capa.recommended_owner && (
                  <p className="text-xs text-muted">
                    Recommended owner:{" "}
                    <span className="font-medium text-ink">{capa.recommended_owner}</span>
                  </p>
                )}
              </div>
            )}
          </InsightSection>

          <InsightSection icon={FileText} title="Complaint Summary">
            <p className="text-sm text-ink">
              {complaint.ai_summary || "No summary available."}
            </p>
          </InsightSection>
        </>
      )}
    </Card>
  );
}
