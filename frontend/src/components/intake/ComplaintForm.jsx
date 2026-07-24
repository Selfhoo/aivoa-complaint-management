import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { RotateCcw, Save, Sparkles, AlertCircle } from "lucide-react";
import { updateField, resetForm, saveComplaint } from "../../store/intakeSlice.js";
import { StatusBadge, Card } from "../common/ui.jsx";

const SOURCE_OPTIONS = [
  "Email",
  "Phone",
  "Customer Portal",
  "Distributor / Wholesaler",
  "Regulatory Authority",
  "Sales Representative",
  "Other",
];

const TYPE_OPTIONS = [
  "Product Quality Defect",
  "Packaging / Labeling Defect",
  "Adverse Event / Reaction",
  "Documentation Discrepancy",
  "Delivery / Logistics Issue",
  "Counterfeit / Tampering Suspicion",
  "Other",
];

const SEVERITY_OPTIONS = ["Critical", "Major", "Minor"];
const PRIORITY_OPTIONS = ["High", "Medium", "Low"];

function Field({ label, field, children }) {
  const isAiFilled = useSelector((s) => s.intake.aiFilledFields.includes(field));
  return (
    <div>
      <label className="field-label flex items-center gap-1.5" htmlFor={field}>
        {label}
        {isAiFilled && (
          <span title="Populated by AI extraction">
            <Sparkles size={12} className="text-primary" />
          </span>
        )}
      </label>
      {children}
    </div>
  );
}

function TextInput({ field, placeholder, mono, ...props }) {
  const dispatch = useDispatch();
  const value = useSelector((s) => s.intake.formData[field]);
  const aiFilled = useSelector((s) => s.intake.aiFilledFields.includes(field));
  return (
    <input
      id={field}
      type="text"
      value={value}
      placeholder={placeholder || "Awaiting AI extraction..."}
      onChange={(e) => dispatch(updateField({ field, value: e.target.value }))}
      className={`field-input ${aiFilled ? "ai-filled" : ""} ${mono ? "mono-code" : ""}`}
      {...props}
    />
  );
}

function DateInput({ field }) {
  const dispatch = useDispatch();
  const value = useSelector((s) => s.intake.formData[field]);
  const aiFilled = useSelector((s) => s.intake.aiFilledFields.includes(field));
  return (
    <input
      id={field}
      type="date"
      value={value || ""}
      onChange={(e) => dispatch(updateField({ field, value: e.target.value }))}
      className={`field-input ${aiFilled ? "ai-filled" : ""}`}
    />
  );
}

function SelectInput({ field, options }) {
  const dispatch = useDispatch();
  const value = useSelector((s) => s.intake.formData[field]);
  const aiFilled = useSelector((s) => s.intake.aiFilledFields.includes(field));
  return (
    <select
      id={field}
      value={value || ""}
      onChange={(e) => dispatch(updateField({ field, value: e.target.value }))}
      className={`field-input ${aiFilled ? "ai-filled" : ""}`}
    >
      <option value="">Awaiting AI extraction...</option>
      {options.map((opt) => (
        <option key={opt} value={opt}>
          {opt}
        </option>
      ))}
    </select>
  );
}

function SectionHeader({ number, title }) {
  return (
    <div className="section-label mb-4">
      <span className="trace-tick" aria-hidden="true" />
      <span>
        {number}. {title}
      </span>
    </div>
  );
}

export default function ComplaintForm() {
  const dispatch = useDispatch();
  const aiFilledFields = useSelector((s) => s.intake.aiFilledFields);
  const completeness = useSelector((s) => s.intake.completeness);
  const saveStatus = useSelector((s) => s.intake.saveStatus);
  const saveError = useSelector((s) => s.intake.saveError);
  const lastSavedComplaint = useSelector((s) => s.intake.lastSavedComplaint);

  const status = lastSavedComplaint?.status || "Pending Triage";

  return (
    <Card>
      <div className="flex items-start justify-between border-b border-line px-6 py-5">
        <div>
          <h2 className="text-base font-bold text-ink">Log Customer Complaint</h2>
          <p className="mt-0.5 text-xs text-muted">API &amp; FDF Quality Assurance Module</p>
        </div>
        <StatusBadge value={status} />
      </div>

      <div className="trace-rail ml-6 space-y-8 px-6 py-6">
        <section>
          <SectionHeader number={1} title="Origin & Customer Details" />
          <div className="grid grid-cols-2 gap-4">
            <Field label="Complaint Source" field="complaint_source">
              <SelectInput field="complaint_source" options={SOURCE_OPTIONS} />
            </Field>
            <Field label="Customer Name" field="customer_name">
              <TextInput field="customer_name" />
            </Field>
          </div>
        </section>

        <section>
          <SectionHeader number={2} title="Product & Batch Identification" />
          <div className="grid grid-cols-2 gap-4">
            <Field label="Product Name" field="product_name">
              <TextInput field="product_name" />
            </Field>
            <Field label="Product Strength / Grade" field="product_strength_grade">
              <TextInput field="product_strength_grade" placeholder="e.g. 500mg Tablet" />
            </Field>
            <Field label="Batch / Lot Number" field="batch_lot_number">
              <TextInput field="batch_lot_number" mono />
            </Field>
            <Field label="Manufacturing Date" field="manufacturing_date">
              <DateInput field="manufacturing_date" />
            </Field>
            <Field label="Expiry Date" field="expiry_date">
              <DateInput field="expiry_date" />
            </Field>
            <div className="grid grid-cols-3 gap-2">
              <div className="col-span-2">
                <Field label="Quantity Affected" field="quantity_affected">
                  <TextInput field="quantity_affected" />
                </Field>
              </div>
              <Field label="Unit" field="quantity_unit">
                <TextInput field="quantity_unit" placeholder="kg" />
              </Field>
            </div>
          </div>
        </section>

        <section>
          <SectionHeader number={3} title="Complaint Details" />
          <div className="grid grid-cols-2 gap-4">
            <Field label="Complaint Type" field="complaint_type">
              <SelectInput field="complaint_type" options={TYPE_OPTIONS} />
            </Field>
            <Field label="Complaint Date" field="complaint_date">
              <DateInput field="complaint_date" />
            </Field>
          </div>
          <div className="mt-4">
            <Field label="Detailed Complaint Description" field="description">
              <textarea
                id="description"
                rows={4}
                value={useSelector((s) => s.intake.formData.description)}
                placeholder="Awaiting AI extraction..."
                onChange={(e) =>
                  dispatch(updateField({ field: "description", value: e.target.value }))
                }
                className={`field-input resize-none ${
                  aiFilledFields.includes("description") ? "ai-filled" : ""
                }`}
              />
            </Field>
          </div>
        </section>

        <section>
          <SectionHeader number={4} title="Initial Assessment & Priority" />
          <div className="grid grid-cols-2 gap-4">
            <Field label="Initial Severity" field="initial_severity">
              <SelectInput field="initial_severity" options={SEVERITY_OPTIONS} />
            </Field>
            <Field label="Priority" field="priority">
              <SelectInput field="priority" options={PRIORITY_OPTIONS} />
            </Field>
          </div>

          {completeness && (
            <div className="mt-4 rounded-lg border border-line bg-paper px-4 py-3">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-ink">
                  AI Completeness Check: {completeness.score}%
                </span>
                {completeness.gated && (
                  <span className="flex items-center gap-1 text-xs font-medium text-severity-major">
                    <AlertCircle size={13} /> More detail needed
                  </span>
                )}
              </div>
              {completeness.gaps?.length > 0 && (
                <ul className="mt-2 space-y-1">
                  {completeness.gaps.map((gap, i) => (
                    <li key={i} className="flex items-start gap-1.5 text-xs text-muted">
                      <span className="trace-tick !h-4 !w-4 flex-none" />
                      {gap}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </section>
      </div>

      <div className="flex items-center justify-between border-t border-line px-6 py-4">
        <button
          type="button"
          onClick={() => dispatch(resetForm())}
          className="btn-secondary"
        >
          <RotateCcw size={15} /> Reset Form
        </button>
        <div className="flex items-center gap-3">
          {saveStatus === "failed" && (
            <span className="text-xs text-severity-critical">{saveError}</span>
          )}
          {saveStatus === "succeeded" && (
            <span className="text-xs text-status-closed">
              Saved as {lastSavedComplaint?.complaint_number}
            </span>
          )}
          <button
            type="button"
            disabled={saveStatus === "loading"}
            onClick={() => dispatch(saveComplaint())}
            className="btn-primary"
          >
            <Save size={15} /> {saveStatus === "loading" ? "Saving..." : "Save Complaint"}
          </button>
        </div>
      </div>
    </Card>
  );
}
