"use client";

import { useState, useRef, useCallback } from "react";
import {
  presignUpload,
  uploadToS3,
  confirmUpload,
  getDocumentStatus,
  getDocument,
  type DocumentResponse,
} from "@/lib/api";
import { StatusBadge } from "./status-badge";

const PIPELINE_STEPS = [
  { key: "uploaded", label: "Uploaded" },
  { key: "queued", label: "Queued" },
  { key: "quality_check", label: "Quality Check" },
  { key: "classifying", label: "Classifying" },
  { key: "classified", label: "Classified" },
  { key: "extracting", label: "Extracting" },
  { key: "validating", label: "Validating" },
  { key: "validated", label: "Validated" },
  { key: "storing", label: "Storing" },
  { key: "matching", label: "Matching" },
  { key: "completed", label: "Completed" },
];
const STEP_KEYS = PIPELINE_STEPS.map((s) => s.key);
const TERMINAL = ["completed", "rejected", "failed", "exception"];

const ACCEPT = "image/jpeg,image/png,application/pdf";
const MAX_SIZE = 10 * 1024 * 1024;

function formatBytes(b: number): string {
  if (b < 1024) return b + " B";
  if (b < 1048576) return (b / 1024).toFixed(1) + " KB";
  return (b / 1048576).toFixed(1) + " MB";
}

type UploadPhase =
  | "idle"
  | "presigning"
  | "uploading"
  | "confirming"
  | "processing"
  | "done"
  | "error";

export function UploadCard() {
  const [file, setFile] = useState<File | null>(null);
  const [phase, setPhase] = useState<UploadPhase>("idle");
  const [dragOver, setDragOver] = useState(false);
  const [currentStatus, setCurrentStatus] = useState<string>("");
  const [statusMessage, setStatusMessage] = useState<string>("");
  const [result, setResult] = useState<DocumentResponse | null>(null);
  const [errorMsg, setErrorMsg] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const pollingRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const selectFile = useCallback((f: File) => {
    if (f.size > MAX_SIZE) {
      setErrorMsg(`File too large (${formatBytes(f.size)}). Max 10 MB.`);
      return;
    }
    const allowed = ["image/jpeg", "image/png", "application/pdf"];
    if (!allowed.includes(f.type)) {
      setErrorMsg("Unsupported file type. Use JPEG, PNG, or PDF.");
      return;
    }
    setFile(f);
    setErrorMsg("");
    setPhase("idle");
    setResult(null);
    setCurrentStatus("");
  }, []);

  function clearFile() {
    setFile(null);
    setPhase("idle");
    setResult(null);
    setCurrentStatus("");
    setStatusMessage("");
    setErrorMsg("");
    if (inputRef.current) inputRef.current.value = "";
    if (pollingRef.current) clearTimeout(pollingRef.current);
  }

  async function handleUpload() {
    if (!file) return;
    setErrorMsg("");
    setResult(null);

    try {
      setPhase("presigning");
      const presign = await presignUpload(
        file.name,
        file.type || "application/octet-stream",
        file.size,
        "web_upload"
      );

      setPhase("uploading");
      await uploadToS3(presign.upload_url, file);

      setPhase("confirming");
      await confirmUpload(presign.document_id);

      setPhase("processing");
      setCurrentStatus("queued");
      setStatusMessage("Document queued for processing");
      pollStatus(presign.document_id);
    } catch (e) {
      setPhase("error");
      setErrorMsg(e instanceof Error ? e.message : "Upload failed");
    }
  }

  function pollStatus(docId: string) {
    const poll = async () => {
      try {
        const data = await getDocumentStatus(docId);
        setCurrentStatus(data.status);
        setStatusMessage(data.status_message || data.status);

        if (TERMINAL.includes(data.status)) {
          setPhase("done");
          if (data.status === "completed") {
            const doc = await getDocument(docId);
            setResult(doc);
          }
          return;
        }
      } catch {
        // retry on error
      }
      pollingRef.current = setTimeout(poll, 2000);
    };
    pollingRef.current = setTimeout(poll, 2000);
  }

  const isProcessing =
    phase === "presigning" ||
    phase === "uploading" ||
    phase === "confirming" ||
    phase === "processing";

  const fileExt = file?.name.split(".").pop()?.toUpperCase();

  return (
    <div className="space-y-5">
      {/* Drop zone */}
      <div
        className="relative rounded-2xl p-10 text-center transition-all duration-300 cursor-pointer group"
        style={{
          background: dragOver ? "var(--v-green-pale)" : "var(--v-surface)",
          border: `2px dashed ${dragOver ? "var(--v-green)" : "var(--v-border)"}`,
          boxShadow: dragOver ? "0 0 0 4px var(--v-green-glow)" : "var(--v-shadow-sm)",
        }}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (e.dataTransfer.files.length > 0)
            selectFile(e.dataTransfer.files[0]);
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept={ACCEPT}
          className="hidden"
          onChange={(e) => {
            if (e.target.files?.[0]) selectFile(e.target.files[0]);
          }}
        />
        <div className="flex flex-col items-center gap-4">
          {/* Upload icon */}
          <div
            className="w-16 h-16 rounded-2xl flex items-center justify-center transition-all duration-300 group-hover:scale-105"
            style={{
              background: dragOver ? "var(--v-green-glow)" : "var(--v-bg)",
              border: `1px solid ${dragOver ? "var(--v-green)" : "var(--v-border-light)"}`,
            }}
          >
            <svg
              width="28"
              height="28"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{ color: dragOver ? "var(--v-green)" : "var(--v-text-muted)" }}
              className="transition-colors duration-300"
            >
              <path d="M21 15v4a2 2 0 01-2 2H5a2 2 0 01-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          </div>

          <div>
            <p className="text-sm" style={{ color: "var(--v-text-secondary)" }}>
              Drop a file here or{" "}
              <span className="font-semibold" style={{ color: "var(--v-green)" }}>
                browse
              </span>
            </p>
            <p className="text-xs mt-1.5" style={{ color: "var(--v-text-muted)" }}>
              JPEG, PNG, or PDF up to 10 MB
            </p>
          </div>

          {/* Document type chips */}
          <div className="flex items-center gap-2 mt-1">
            {[
              { label: "入庫票", sub: "Tally Sheet" },
              { label: "請求書", sub: "Invoice" },
              { label: "納品書", sub: "Delivery Slip" },
            ].map((doc) => (
              <span
                key={doc.label}
                className="px-3 py-1.5 rounded-lg text-xs"
                style={{
                  background: "var(--v-bg)",
                  border: "1px solid var(--v-border-light)",
                  color: "var(--v-text-tertiary)",
                }}
              >
                <span className="font-medium" style={{ color: "var(--v-text-secondary)" }}>
                  {doc.label}
                </span>{" "}
                {doc.sub}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Selected file */}
      {file && (
        <div
          className="flex items-center justify-between rounded-xl px-5 py-4 animate-scale-in"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow-sm)",
          }}
        >
          <div className="flex items-center gap-4 min-w-0">
            {/* File type badge */}
            <div
              className="w-10 h-10 rounded-lg flex items-center justify-center shrink-0 text-xs font-bold tracking-wider"
              style={{
                background: "var(--v-green-pale)",
                color: "var(--v-green)",
              }}
            >
              {fileExt}
            </div>
            <div className="min-w-0">
              <p
                className="text-sm font-medium truncate"
                style={{ color: "var(--v-text)" }}
              >
                {file.name}
              </p>
              <p className="text-xs" style={{ color: "var(--v-text-muted)" }}>
                {formatBytes(file.size)}
              </p>
            </div>
          </div>
          <button
            onClick={(e) => {
              e.stopPropagation();
              clearFile();
            }}
            className="p-2 rounded-lg transition-all duration-200"
            style={{ color: "var(--v-text-muted)" }}
            onMouseEnter={(e) => {
              e.currentTarget.style.color = "var(--v-status-error)";
              e.currentTarget.style.background = "var(--v-status-error-bg)";
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.color = "var(--v-text-muted)";
              e.currentTarget.style.background = "transparent";
            }}
          >
            <svg
              width="16"
              height="16"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinecap="round"
              strokeLinejoin="round"
            >
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
      )}

      {/* Error */}
      {errorMsg && (
        <div
          className="flex items-center gap-3 text-sm rounded-xl px-5 py-4 animate-scale-in"
          style={{
            background: "var(--v-status-error-bg)",
            color: "var(--v-status-error)",
            border: "1px solid rgba(196, 48, 48, 0.1)",
          }}
        >
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="shrink-0">
            <circle cx="12" cy="12" r="10" />
            <line x1="15" y1="9" x2="9" y2="15" />
            <line x1="9" y1="9" x2="15" y2="15" />
          </svg>
          {errorMsg}
        </div>
      )}

      {/* Upload button */}
      <button
        onClick={handleUpload}
        disabled={!file || isProcessing}
        className="w-full py-3.5 text-white text-sm font-medium rounded-xl transition-all duration-200 disabled:opacity-40 disabled:cursor-not-allowed"
        style={{
          background: !file || isProcessing ? "var(--v-text-muted)" : "var(--v-green)",
          boxShadow:
            !file || isProcessing
              ? "none"
              : "0 2px 8px rgba(26, 122, 92, 0.25)",
        }}
        onMouseEnter={(e) => {
          if (file && !isProcessing) {
            e.currentTarget.style.background = "var(--v-green-light)";
            e.currentTarget.style.boxShadow =
              "0 4px 16px rgba(26, 122, 92, 0.35)";
            e.currentTarget.style.transform = "translateY(-1px)";
          }
        }}
        onMouseLeave={(e) => {
          if (file && !isProcessing) {
            e.currentTarget.style.background = "var(--v-green)";
            e.currentTarget.style.boxShadow =
              "0 2px 8px rgba(26, 122, 92, 0.25)";
            e.currentTarget.style.transform = "translateY(0)";
          }
        }}
      >
        {phase === "presigning"
          ? "Preparing..."
          : phase === "uploading"
            ? "Uploading to S3..."
            : phase === "confirming"
              ? "Confirming..."
              : phase === "processing"
                ? "Processing..."
                : "Upload & Process"}
      </button>

      {/* Pipeline status */}
      {currentStatus && (
        <div
          className="rounded-2xl p-6 animate-fade-up"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow)",
          }}
        >
          <div className="flex items-center justify-between mb-5">
            <h3
              className="text-xs font-medium tracking-widest uppercase"
              style={{ color: "var(--v-text-tertiary)" }}
            >
              Processing Pipeline
            </h3>
            {statusMessage && (
              <span className="text-xs" style={{ color: "var(--v-text-muted)" }}>
                {statusMessage}
              </span>
            )}
          </div>

          {/* Horizontal pipeline */}
          <div className="space-y-3">
            {PIPELINE_STEPS.map((step, i) => {
              const stepIdx = i;
              const currentIdx = STEP_KEYS.indexOf(currentStatus);
              const isFailed =
                TERMINAL.includes(currentStatus) &&
                currentStatus !== "completed";

              let dotColor = "var(--v-border)";
              let lineColor = "var(--v-border-light)";
              let textColor = "var(--v-text-muted)";
              let fontWeight = "400";
              let isActive = false;

              if (isFailed && stepIdx <= currentIdx) {
                dotColor = "var(--v-status-error)";
                lineColor = "var(--v-status-error-bg)";
                textColor = "var(--v-status-error)";
              } else if (stepIdx < currentIdx) {
                dotColor = "var(--v-green)";
                lineColor = "var(--v-green-pale)";
                textColor = "var(--v-green)";
              } else if (stepIdx === currentIdx) {
                isActive = true;
                dotColor =
                  currentStatus === "completed"
                    ? "var(--v-green)"
                    : "var(--v-green)";
                textColor = "var(--v-text)";
                fontWeight = "600";
              }

              return (
                <div
                  key={step.key}
                  className="flex items-center gap-3 animate-slide-in"
                  style={{ animationDelay: `${i * 40}ms`, opacity: 0 }}
                >
                  {/* Dot + line */}
                  <div className="flex flex-col items-center w-4 shrink-0">
                    <div
                      className="w-3 h-3 rounded-full transition-all duration-300 shrink-0"
                      style={{
                        background: dotColor,
                        boxShadow:
                          isActive && currentStatus !== "completed"
                            ? `0 0 0 4px ${isFailed ? "var(--v-status-error-bg)" : "var(--v-green-pale)"}`
                            : "none",
                        animation:
                          isActive && !TERMINAL.includes(currentStatus)
                            ? "pulse-dot 2s ease-in-out infinite"
                            : "none",
                      }}
                    />
                    {i < PIPELINE_STEPS.length - 1 && (
                      <div
                        className="w-[2px] h-3 mt-0.5"
                        style={{ background: lineColor }}
                      />
                    )}
                  </div>

                  {/* Label */}
                  <span
                    className="text-xs transition-all duration-300"
                    style={{
                      color: textColor,
                      fontWeight,
                    }}
                  >
                    {step.label}
                    {isActive && !TERMINAL.includes(currentStatus) && (
                      <span className="ml-1.5 opacity-50">...</span>
                    )}
                    {stepIdx < currentIdx && (
                      <svg
                        width="12"
                        height="12"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        className="inline ml-1.5 -mt-0.5"
                      >
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    )}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Results */}
      {result && (
        <div
          className="rounded-2xl overflow-hidden animate-fade-up"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow)",
          }}
        >
          <div
            className="flex items-center justify-between px-6 py-4"
            style={{ borderBottom: "1px solid var(--v-border-light)" }}
          >
            <h3
              className="text-xs font-medium tracking-widest uppercase"
              style={{ color: "var(--v-text-tertiary)" }}
            >
              Extraction Result
            </h3>
            <StatusBadge status={result.status} />
          </div>
          <pre
            className="p-6 text-xs leading-relaxed overflow-auto max-h-80 font-mono"
            style={{
              background: "#1a1a1a",
              color: "#e0ddd8",
              margin: 0,
            }}
          >
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
