import React, { useRef, useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { UploadCloud, FileText, Send, Sparkles } from "lucide-react";
import {
  setRawText,
  setUploadedFileName,
  extractFromText,
  extractFromFile,
  sendChatMessage,
} from "../../store/intakeSlice.js";
import { Card, ProgressBar } from "../common/ui.jsx";

function Dropzone() {
  const dispatch = useDispatch();
  const inputRef = useRef(null);
  const [isDragging, setIsDragging] = useState(false);
  const uploadedFileName = useSelector((s) => s.intake.uploadedFileName);
  const extractionStatus = useSelector((s) => s.intake.extractionStatus);

  const handleFile = (file) => {
    if (!file) return;
    dispatch(setUploadedFileName(file.name));
    dispatch(extractFromFile(file));
  };

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setIsDragging(true);
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setIsDragging(false);
        handleFile(e.dataTransfer.files?.[0]);
      }}
      onClick={() => inputRef.current?.click()}
      className={`flex cursor-pointer flex-col items-center gap-2 rounded-xl2 border-2 border-dashed px-4 py-6 text-center transition-colors ${
        isDragging ? "border-primary bg-primary-soft" : "border-line bg-paper hover:border-primary/50"
      }`}
    >
      <UploadCloud size={22} className="text-primary" />
      <p className="text-sm text-ink">
        Drag &amp; drop complaint document here
        <br />
        <span className="text-primary underline">or click to browse</span>
      </p>
      <input
        ref={inputRef}
        type="file"
        accept=".pdf,.docx,.txt,.eml"
        className="hidden"
        onChange={(e) => handleFile(e.target.files?.[0])}
        disabled={extractionStatus === "loading"}
      />
      {uploadedFileName && (
        <p className="mt-1 flex items-center gap-1.5 text-xs text-muted">
          <FileText size={13} /> {uploadedFileName}
        </p>
      )}
    </div>
  );
}

function PasteText() {
  const dispatch = useDispatch();
  const rawText = useSelector((s) => s.intake.rawText);
  const extractionStatus = useSelector((s) => s.intake.extractionStatus);

  return (
    <div className="space-y-2">
      <textarea
        rows={4}
        value={rawText}
        onChange={(e) => dispatch(setRawText(e.target.value))}
        placeholder="Paste the complaint email or text here..."
        className="field-input resize-none"
      />
      <button
        type="button"
        disabled={!rawText.trim() || extractionStatus === "loading"}
        onClick={() => dispatch(extractFromText(rawText))}
        className="btn-primary w-full"
      >
        <Sparkles size={15} />
        {extractionStatus === "loading" ? "Analyzing..." : "Extract Complaint Details"}
      </button>
    </div>
  );
}

function ExtractionProgress() {
  const status = useSelector((s) => s.intake.extractionStatus);
  const progress = useSelector((s) => s.intake.extractionProgress);
  const error = useSelector((s) => s.intake.error);

  if (status === "idle") return null;

  return (
    <div className="space-y-2 rounded-lg border border-line bg-paper px-4 py-3">
      <div className="flex items-center justify-between text-xs font-medium text-ink">
        <span>Extraction Progress</span>
        <span>{Math.round(progress)}%</span>
      </div>
      <ProgressBar value={progress} />
      <p className="text-xs text-muted">
        {status === "loading" && "Analyzing document content and extracting key details. Please wait, this may take a few moments."}
        {status === "succeeded" && "Extraction complete - review the populated fields on the left."}
        {status === "failed" && (
          <span className="text-severity-critical">{error}</span>
        )}
      </p>
    </div>
  );
}

function ChatPanel() {
  const dispatch = useDispatch();
  const [draft, setDraft] = useState("");
  const messages = useSelector((s) => s.intake.chatMessages);
  const chatStatus = useSelector((s) => s.intake.chatStatus);
  const extractionStatus = useSelector((s) => s.intake.extractionStatus);

  const submit = () => {
    const trimmed = draft.trim();
    if (!trimmed || chatStatus === "loading") return;
    dispatch(sendChatMessage(trimmed));
    setDraft("");
  };

  return (
    <div className="flex flex-1 flex-col">
      <div className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted">
        AI Assistant
      </div>
      <div
        className="flex-1 space-y-2.5 overflow-y-auto rounded-lg border border-line bg-paper p-3"
        style={{ minHeight: "9rem", maxHeight: "16rem" }}
      >
        {messages.length === 0 && (
          <div className="flex items-start gap-2 rounded-lg bg-primary-soft px-3 py-2 text-xs text-primary-dark">
            <Sparkles size={14} className="mt-0.5 flex-none" />
            {extractionStatus === "succeeded"
              ? "Fields extracted. Ask me anything about this complaint, or review and save the form."
              : "Upload a complaint document or paste text above. I'll automatically extract the details and populate the form for you."}
          </div>
        )}
        {messages.map((m) => (
          <div
            key={m.id}
            className={`max-w-[85%] rounded-lg px-3 py-2 text-xs ${
              m.role === "user"
                ? "ml-auto bg-primary text-white"
                : `bg-surface border border-line ${m.isError ? "text-severity-critical" : "text-ink"}`
            }`}
          >
            {m.content}
          </div>
        ))}
        {chatStatus === "loading" && (
          <div className="max-w-[70%] rounded-lg border border-line bg-surface px-3 py-2 text-xs text-muted">
            Thinking...
          </div>
        )}
      </div>
      <div className="mt-2 flex items-center gap-2">
        <input
          type="text"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
          placeholder="Ask me anything about this complaint..."
          className="field-input"
        />
        <button
          type="button"
          onClick={submit}
          disabled={!draft.trim() || chatStatus === "loading"}
          className="btn-primary !px-3"
          aria-label="Send"
        >
          <Send size={15} />
        </button>
      </div>
      <p className="mt-1.5 text-center text-[11px] text-muted">
        AI responses may contain errors. Please verify information.
      </p>
    </div>
  );
}

export default function AIAssistantPanel() {
  return (
    <Card className="flex h-full flex-col">
      <div className="flex items-center justify-between border-b border-line px-6 py-5">
        <div className="flex items-center gap-2">
          <Sparkles size={16} className="text-primary" />
          <h2 className="text-base font-bold text-ink">AI Complaint Intake Assistant</h2>
        </div>
        <span className="rounded-full bg-primary-soft px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-primary-dark">
          Beta
        </span>
      </div>

      <div className="flex flex-1 flex-col gap-5 px-6 py-6">
        <Dropzone />
        <div className="flex items-center gap-3">
          <div className="h-px flex-1 bg-line" />
          <span className="text-xs font-medium text-muted">OR</span>
          <div className="h-px flex-1 bg-line" />
        </div>
        <PasteText />
        <p className="-mt-3 rounded-md bg-status-investigationSoft px-3 py-2 text-[11px] text-status-investigation">
          Supported formats: PDF, DOCX, TXT, EML &middot; Max file size 10MB
        </p>
        <ExtractionProgress />
        <ChatPanel />
      </div>
    </Card>
  );
}
