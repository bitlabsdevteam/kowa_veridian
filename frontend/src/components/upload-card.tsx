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
  "uploaded",
  "queued",
  "quality_check",
  "classifying",
  "classified",
  "extracting",
  "validating",
  "validated",
  "storing",
  "matching",
  "completed",
];
const TERMINAL = ["completed", "rejected", "failed", "exception"];

const ACCEPT = "image/jpeg,image/png,application/pdf";
const MAX_SIZE = 10 * 1024 * 1024;

function formatBytes(b: number): string {
  if (b < 1024) return b + " B";
  if (b < 1048576) return (b / 1024).toFixed(1) + " KB";
  return (b / 1048576).toFixed(1) + " MB";
}

type UploadPhase = "idle" | "presigning" | "uploading" | "confirming" | "processing" | "done" | "error";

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
        "web_upload",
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

  const isProcessing = phase === "presigning" || phase === "uploading" || phase === "confirming" || phase === "processing";

  return (
    <div className="space-y-4">
      {/* Drop zone */}
      <div
        className={`relative border-2 border-dashed rounded-xl p-8 text-center transition-all cursor-pointer ${
          dragOver
            ? "border-indigo-400 bg-indigo-50"
            : "border-slate-300 hover:border-slate-400 bg-white"
        }`}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          if (e.dataTransfer.files.length > 0) selectFile(e.dataTransfer.files[0]);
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
        <div className="flex flex-col items-center gap-2">
          <svg
            className="w-10 h-10 text-slate-400"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M12 16.5V9.75m0 0 3 3m-3-3-3 3M6.75 19.5a4.5 4.5 0 0 1-1.41-8.775 5.25 5.25 0 0 1 10.233-2.33 3 3 0 0 1 3.758 3.848A3.752 3.752 0 0 1 18 19.5H6.75Z"
            />
          </svg>
          <p className="text-sm text-slate-600">
            Drop a file here or <span className="text-indigo-600 font-medium">browse</span>
          </p>
          <p className="text-xs text-slate-400">
            JPEG, PNG, or PDF up to 10 MB
          </p>
          <p className="text-xs text-slate-400">
            Tally sheets (入庫票), invoices (請求書), delivery slips (納品書)
          </p>
        </div>
      </div>

      {/* Selected file */}
      {file && (
        <div className="flex items-center justify-between bg-slate-50 rounded-lg px-4 py-3">
          <div className="flex items-center gap-3 min-w-0">
            <svg className="w-5 h-5 text-slate-400 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
            </svg>
            <div className="min-w-0">
              <p className="text-sm font-medium text-slate-900 truncate">
                {file.name}
              </p>
              <p className="text-xs text-slate-500">{formatBytes(file.size)}</p>
            </div>
          </div>
          <button
            onClick={(e) => {
              e.stopPropagation();
              clearFile();
            }}
            className="text-slate-400 hover:text-slate-600 p-1"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18 18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
      )}

      {/* Error */}
      {errorMsg && (
        <div className="bg-red-50 text-red-700 text-sm rounded-lg px-4 py-3">
          {errorMsg}
        </div>
      )}

      {/* Upload button */}
      <button
        onClick={handleUpload}
        disabled={!file || isProcessing}
        className="w-full py-2.5 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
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
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <h3 className="text-sm font-medium text-slate-900 mb-3">
            Processing Pipeline
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {PIPELINE_STEPS.map((step) => {
              const stepIdx = PIPELINE_STEPS.indexOf(step);
              const currentIdx = PIPELINE_STEPS.indexOf(currentStatus);
              const isFailed = TERMINAL.includes(currentStatus) && currentStatus !== "completed";

              let style = "bg-slate-100 text-slate-500";
              if (isFailed && stepIdx <= currentIdx) {
                style = "bg-red-100 text-red-700";
              } else if (stepIdx < currentIdx) {
                style = "bg-green-100 text-green-700";
              } else if (stepIdx === currentIdx) {
                style =
                  currentStatus === "completed"
                    ? "bg-green-100 text-green-700"
                    : "bg-indigo-100 text-indigo-700 animate-pulse";
              }

              return (
                <span
                  key={step}
                  className={`px-2 py-1 rounded text-xs font-medium ${style}`}
                >
                  {step.replace(/_/g, " ")}
                </span>
              );
            })}
          </div>
          {statusMessage && (
            <p className="text-xs text-slate-500 mt-2">{statusMessage}</p>
          )}
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="bg-white rounded-xl border border-slate-200 p-4">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-medium text-slate-900">
              Extraction Result
            </h3>
            <StatusBadge status={result.status} />
          </div>
          <pre className="bg-slate-900 text-slate-200 p-4 rounded-lg text-xs overflow-auto max-h-80">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}
