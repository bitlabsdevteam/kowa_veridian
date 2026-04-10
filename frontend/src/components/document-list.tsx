"use client";

import { useState, useEffect, useCallback } from "react";
import {
  listDocuments,
  type DocumentResponse,
  type PaginatedDocuments,
} from "@/lib/api";
import { StatusBadge } from "./status-badge";

const STATUSES = [
  "",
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
  "rejected",
  "failed",
  "exception",
];

const DOC_TYPES = ["", "tally_sheet", "invoice", "delivery_slip"];

const DOC_TYPE_LABELS: Record<string, string> = {
  "": "All types",
  tally_sheet: "入庫票  Tally Sheet",
  invoice: "請求書  Invoice",
  delivery_slip: "納品書  Delivery Slip",
};

function formatBytes(b: number): string {
  if (b < 1024) return b + " B";
  if (b < 1048576) return (b / 1024).toFixed(1) + " KB";
  return (b / 1048576).toFixed(1) + " MB";
}

function formatDate(d: string | null): string {
  if (!d) return "-";
  return new Date(d).toLocaleString("ja-JP", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getFileIcon(mimeType: string) {
  if (mimeType.startsWith("image/")) {
    return (
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
        <rect x="3" y="3" width="18" height="18" rx="2" ry="2" />
        <circle cx="8.5" cy="8.5" r="1.5" />
        <polyline points="21 15 16 10 5 21" />
      </svg>
    );
  }
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
      <polyline points="14 2 14 8 20 8" />
    </svg>
  );
}

export function DocumentList() {
  const [data, setData] = useState<PaginatedDocuments | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [expanded, setExpanded] = useState<string | null>(null);

  const fetchDocs = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await listDocuments({
        page,
        page_size: 20,
        status: statusFilter || undefined,
        document_type: typeFilter || undefined,
      });
      setData(result);
    } catch {
      setError("Failed to fetch documents");
    } finally {
      setLoading(false);
    }
  }, [page, statusFilter, typeFilter]);

  useEffect(() => {
    fetchDocs();
  }, [fetchDocs]);

  return (
    <div className="space-y-5">
      {/* Filters bar */}
      <div
        className="flex flex-wrap gap-3 items-center rounded-xl px-5 py-4"
        style={{
          background: "var(--v-surface)",
          border: "1px solid var(--v-border-light)",
          boxShadow: "var(--v-shadow-sm)",
        }}
      >
        <div className="flex items-center gap-2">
          <svg
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            style={{ color: "var(--v-text-muted)" }}
          >
            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
          </svg>
          <span
            className="text-xs font-medium tracking-wide uppercase"
            style={{ color: "var(--v-text-tertiary)" }}
          >
            Filter
          </span>
        </div>

        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg text-sm outline-none cursor-pointer transition-all duration-200"
          style={{
            background: "var(--v-bg)",
            border: "1px solid var(--v-border)",
            color: statusFilter ? "var(--v-text)" : "var(--v-text-secondary)",
          }}
          onFocus={(e) => {
            e.currentTarget.style.borderColor = "var(--v-green)";
            e.currentTarget.style.boxShadow =
              "0 0 0 3px var(--v-green-glow)";
          }}
          onBlur={(e) => {
            e.currentTarget.style.borderColor = "var(--v-border)";
            e.currentTarget.style.boxShadow = "none";
          }}
        >
          <option value="">All statuses</option>
          {STATUSES.filter(Boolean).map((s) => (
            <option key={s} value={s}>
              {s.replace(/_/g, " ")}
            </option>
          ))}
        </select>

        <select
          value={typeFilter}
          onChange={(e) => {
            setTypeFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 rounded-lg text-sm outline-none cursor-pointer transition-all duration-200"
          style={{
            background: "var(--v-bg)",
            border: "1px solid var(--v-border)",
            color: typeFilter ? "var(--v-text)" : "var(--v-text-secondary)",
          }}
          onFocus={(e) => {
            e.currentTarget.style.borderColor = "var(--v-green)";
            e.currentTarget.style.boxShadow =
              "0 0 0 3px var(--v-green-glow)";
          }}
          onBlur={(e) => {
            e.currentTarget.style.borderColor = "var(--v-border)";
            e.currentTarget.style.boxShadow = "none";
          }}
        >
          {DOC_TYPES.map((t) => (
            <option key={t} value={t}>
              {DOC_TYPE_LABELS[t] || t}
            </option>
          ))}
        </select>

        <button
          onClick={fetchDocs}
          className="flex items-center gap-1.5 px-3 py-2 text-sm rounded-lg transition-all duration-200"
          style={{
            color: "var(--v-text-secondary)",
            border: "1px solid var(--v-border)",
            background: "var(--v-bg)",
          }}
          onMouseEnter={(e) => {
            e.currentTarget.style.borderColor = "var(--v-green)";
            e.currentTarget.style.color = "var(--v-green)";
          }}
          onMouseLeave={(e) => {
            e.currentTarget.style.borderColor = "var(--v-border)";
            e.currentTarget.style.color = "var(--v-text-secondary)";
          }}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
            <polyline points="23 4 23 10 17 10" />
            <path d="M20.49 15a9 9 0 11-2.12-9.36L23 10" />
          </svg>
          Refresh
        </button>

        {data && (
          <span
            className="text-xs ml-auto tabular-nums"
            style={{ color: "var(--v-text-muted)" }}
          >
            {data.pagination.total_items} document
            {data.pagination.total_items !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      {/* Error */}
      {error && (
        <div
          className="flex items-center gap-3 text-sm rounded-xl px-5 py-4"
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
          {error}
        </div>
      )}

      {/* Loading skeleton */}
      {loading && !data && (
        <div
          className="rounded-2xl overflow-hidden"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
          }}
        >
          {Array.from({ length: 5 }).map((_, i) => (
            <div
              key={i}
              className="flex items-center gap-4 px-6 py-4"
              style={{
                borderBottom: i < 4 ? "1px solid var(--v-border-light)" : "none",
                opacity: 1 - i * 0.15,
              }}
            >
              <div
                className="w-10 h-10 rounded-lg"
                style={{
                  background: `linear-gradient(90deg, var(--v-border-light) 25%, var(--v-bg) 50%, var(--v-border-light) 75%)`,
                  backgroundSize: "200% 100%",
                  animation: "shimmer 1.5s ease-in-out infinite",
                }}
              />
              <div className="flex-1 space-y-2">
                <div
                  className="h-3 rounded-full w-48"
                  style={{
                    background: `linear-gradient(90deg, var(--v-border-light) 25%, var(--v-bg) 50%, var(--v-border-light) 75%)`,
                    backgroundSize: "200% 100%",
                    animation: "shimmer 1.5s ease-in-out infinite",
                    animationDelay: `${i * 0.1}s`,
                  }}
                />
                <div
                  className="h-2.5 rounded-full w-24"
                  style={{
                    background: `linear-gradient(90deg, var(--v-border-light) 25%, var(--v-bg) 50%, var(--v-border-light) 75%)`,
                    backgroundSize: "200% 100%",
                    animation: "shimmer 1.5s ease-in-out infinite",
                    animationDelay: `${i * 0.1 + 0.05}s`,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Empty state */}
      {data && data.data.length === 0 && (
        <div
          className="text-center py-16 rounded-2xl animate-fade-up"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow-sm)",
          }}
        >
          <div
            className="w-16 h-16 rounded-2xl mx-auto mb-4 flex items-center justify-center"
            style={{
              background: "var(--v-bg)",
              border: "1px solid var(--v-border-light)",
            }}
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
              strokeLinejoin="round"
              style={{ color: "var(--v-text-muted)" }}
            >
              <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8z" />
              <polyline points="14 2 14 8 20 8" />
              <line x1="16" y1="13" x2="8" y2="13" />
              <line x1="16" y1="17" x2="8" y2="17" />
            </svg>
          </div>
          <p className="text-sm" style={{ color: "var(--v-text-secondary)" }}>
            No documents found
          </p>
          <p className="text-xs mt-1" style={{ color: "var(--v-text-muted)" }}>
            Upload a document to get started
          </p>
        </div>
      )}

      {/* Table */}
      {data && data.data.length > 0 && (
        <div
          className="rounded-2xl overflow-hidden animate-fade-up"
          style={{
            background: "var(--v-surface)",
            border: "1px solid var(--v-border-light)",
            boxShadow: "var(--v-shadow)",
          }}
        >
          <table className="w-full text-sm">
            <thead>
              <tr
                style={{
                  borderBottom: "1px solid var(--v-border)",
                  background: "var(--v-bg)",
                }}
              >
                <th
                  className="text-left px-6 py-3.5 text-xs font-medium tracking-widest uppercase"
                  style={{ color: "var(--v-text-tertiary)" }}
                >
                  Document
                </th>
                <th
                  className="text-left px-4 py-3.5 text-xs font-medium tracking-widest uppercase"
                  style={{ color: "var(--v-text-tertiary)" }}
                >
                  Type
                </th>
                <th
                  className="text-left px-4 py-3.5 text-xs font-medium tracking-widest uppercase"
                  style={{ color: "var(--v-text-tertiary)" }}
                >
                  Status
                </th>
                <th
                  className="text-left px-4 py-3.5 text-xs font-medium tracking-widest uppercase hidden sm:table-cell"
                  style={{ color: "var(--v-text-tertiary)" }}
                >
                  Size
                </th>
                <th
                  className="text-left px-4 py-3.5 text-xs font-medium tracking-widest uppercase hidden sm:table-cell"
                  style={{ color: "var(--v-text-tertiary)" }}
                >
                  Uploaded
                </th>
              </tr>
            </thead>
            <tbody>
              {data.data.map((doc, i) => (
                <DocumentRow
                  key={doc.id}
                  doc={doc}
                  expanded={expanded === doc.id}
                  onToggle={() =>
                    setExpanded(expanded === doc.id ? null : doc.id)
                  }
                  index={i}
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {data && data.pagination.total_pages > 1 && (
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="flex items-center gap-1.5 px-4 py-2 text-sm rounded-lg transition-all duration-200 disabled:opacity-30"
            style={{
              border: "1px solid var(--v-border)",
              color: "var(--v-text-secondary)",
              background: "var(--v-surface)",
            }}
            onMouseEnter={(e) => {
              if (page !== 1) {
                e.currentTarget.style.borderColor = "var(--v-green)";
                e.currentTarget.style.color = "var(--v-green)";
              }
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.borderColor = "var(--v-border)";
              e.currentTarget.style.color = "var(--v-text-secondary)";
            }}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="15 18 9 12 15 6" />
            </svg>
            Previous
          </button>

          <span
            className="text-sm tabular-nums px-3"
            style={{ color: "var(--v-text-tertiary)" }}
          >
            <span style={{ color: "var(--v-text)" }} className="font-medium">
              {page}
            </span>{" "}
            / {data.pagination.total_pages}
          </span>

          <button
            onClick={() =>
              setPage((p) =>
                Math.min(data.pagination.total_pages, p + 1)
              )
            }
            disabled={page === data.pagination.total_pages}
            className="flex items-center gap-1.5 px-4 py-2 text-sm rounded-lg transition-all duration-200 disabled:opacity-30"
            style={{
              border: "1px solid var(--v-border)",
              color: "var(--v-text-secondary)",
              background: "var(--v-surface)",
            }}
            onMouseEnter={(e) => {
              if (page !== data.pagination.total_pages) {
                e.currentTarget.style.borderColor = "var(--v-green)";
                e.currentTarget.style.color = "var(--v-green)";
              }
            }}
            onMouseLeave={(e) => {
              e.currentTarget.style.borderColor = "var(--v-border)";
              e.currentTarget.style.color = "var(--v-text-secondary)";
            }}
          >
            Next
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <polyline points="9 18 15 12 9 6" />
            </svg>
          </button>
        </div>
      )}
    </div>
  );
}

function DocumentRow({
  doc,
  expanded,
  onToggle,
  index,
}: {
  doc: DocumentResponse;
  expanded: boolean;
  onToggle: () => void;
  index: number;
}) {
  const filename = doc.original_filename || doc.s3_key.split("/").pop();
  const ext = filename?.split(".").pop()?.toUpperCase() || "FILE";

  return (
    <>
      <tr
        className="cursor-pointer transition-all duration-200"
        style={{
          borderBottom: expanded ? "none" : "1px solid var(--v-border-light)",
          background: expanded ? "var(--v-green-glow)" : "transparent",
        }}
        onClick={onToggle}
        onMouseEnter={(e) => {
          if (!expanded)
            e.currentTarget.style.background = "rgba(0, 0, 0, 0.015)";
        }}
        onMouseLeave={(e) => {
          if (!expanded)
            e.currentTarget.style.background = "transparent";
        }}
      >
        <td className="px-6 py-3.5">
          <div className="flex items-center gap-3">
            {/* File type icon */}
            <div
              className="w-9 h-9 rounded-lg flex items-center justify-center shrink-0 transition-all duration-200"
              style={{
                background: expanded ? "var(--v-green-pale)" : "var(--v-bg)",
                border: `1px solid ${expanded ? "rgba(26, 122, 92, 0.15)" : "var(--v-border-light)"}`,
                color: expanded ? "var(--v-green)" : "var(--v-text-muted)",
              }}
            >
              {getFileIcon(doc.mime_type)}
            </div>
            <div className="min-w-0">
              <p
                className="text-sm font-medium truncate max-w-[240px]"
                style={{ color: "var(--v-text)" }}
              >
                {filename}
              </p>
              <p
                className="text-xs"
                style={{ color: "var(--v-text-muted)" }}
              >
                {ext}
              </p>
            </div>
          </div>
        </td>
        <td className="px-4 py-3.5">
          <span className="text-sm" style={{ color: "var(--v-text-secondary)" }}>
            {doc.document_type
              ? DOC_TYPE_LABELS[doc.document_type] ||
                doc.document_type.replace(/_/g, " ")
              : "-"}
          </span>
        </td>
        <td className="px-4 py-3.5">
          <StatusBadge status={doc.status} />
        </td>
        <td
          className="px-4 py-3.5 tabular-nums hidden sm:table-cell"
          style={{ color: "var(--v-text-secondary)" }}
        >
          {formatBytes(doc.file_size_bytes)}
        </td>
        <td
          className="px-4 py-3.5 text-xs hidden sm:table-cell"
          style={{ color: "var(--v-text-muted)" }}
        >
          {formatDate(doc.created_at)}
        </td>
      </tr>
      {expanded && (
        <tr style={{ background: "var(--v-green-glow)" }}>
          <td
            colSpan={5}
            className="px-6 pb-5 pt-1"
          >
            <div
              className="rounded-xl p-5 animate-scale-in"
              style={{
                background: "var(--v-surface)",
                border: "1px solid var(--v-border-light)",
                boxShadow: "var(--v-shadow-sm)",
              }}
            >
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-x-8 gap-y-4 text-xs">
                <Detail label="Document ID" value={doc.id} mono />
                <Detail label="Source" value={doc.source} />
                <Detail label="MIME type" value={doc.mime_type} mono />
                <Detail
                  label="Status message"
                  value={doc.status_message || "-"}
                />
                <Detail
                  label="Quality score"
                  value={
                    doc.image_quality_score !== null
                      ? `${doc.image_quality_score.toFixed(2)} (${doc.quality_check_passed ? "pass" : "fail"})`
                      : "-"
                  }
                />
                <Detail
                  label="Retry count"
                  value={String(doc.retry_count)}
                />
                <Detail label="Batch ID" value={doc.batch_id || "-"} mono />
                <Detail label="Updated" value={formatDate(doc.updated_at)} />
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function Detail({
  label,
  value,
  mono,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div>
      <p
        className="text-[10px] font-medium tracking-wider uppercase mb-0.5"
        style={{ color: "var(--v-text-muted)" }}
      >
        {label}
      </p>
      <p
        className={`text-xs break-all ${mono ? "font-mono" : ""}`}
        style={{ color: "var(--v-text)" }}
      >
        {value}
      </p>
    </div>
  );
}
