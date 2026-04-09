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

const DOC_TYPES = [
  "",
  "tally_sheet",
  "invoice",
  "delivery_slip",
];

const DOC_TYPE_LABELS: Record<string, string> = {
  "": "All types",
  tally_sheet: "Tally sheet (入庫票)",
  invoice: "Invoice (請求書)",
  delivery_slip: "Delivery slip (納品書)",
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
    <div className="space-y-4">
      {/* Filters */}
      <div className="flex flex-wrap gap-3 items-center">
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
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
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500"
        >
          {DOC_TYPES.map((t) => (
            <option key={t} value={t}>
              {DOC_TYPE_LABELS[t] || t}
            </option>
          ))}
        </select>

        <button
          onClick={fetchDocs}
          className="px-3 py-2 text-sm text-slate-600 hover:text-slate-900 border border-slate-300 rounded-lg hover:bg-slate-50 transition-colors"
        >
          Refresh
        </button>

        {data && (
          <span className="text-xs text-slate-500 ml-auto">
            {data.pagination.total_items} document
            {data.pagination.total_items !== 1 ? "s" : ""}
          </span>
        )}
      </div>

      {/* Error */}
      {error && (
        <div className="bg-red-50 text-red-700 text-sm rounded-lg px-4 py-3">
          {error}
        </div>
      )}

      {/* Loading */}
      {loading && !data && (
        <div className="text-center py-12 text-sm text-slate-500">
          Loading...
        </div>
      )}

      {/* Empty state */}
      {data && data.data.length === 0 && (
        <div className="text-center py-12 bg-white rounded-xl border border-slate-200">
          <svg
            className="w-10 h-10 text-slate-300 mx-auto mb-3"
            fill="none"
            viewBox="0 0 24 24"
            stroke="currentColor"
            strokeWidth={1.5}
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"
            />
          </svg>
          <p className="text-sm text-slate-500">No documents found</p>
          <p className="text-xs text-slate-400 mt-1">
            Upload a document to get started
          </p>
        </div>
      )}

      {/* Table */}
      {data && data.data.length > 0 && (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50">
                <th className="text-left px-4 py-3 font-medium text-slate-600">
                  Filename
                </th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">
                  Type
                </th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">
                  Status
                </th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">
                  Size
                </th>
                <th className="text-left px-4 py-3 font-medium text-slate-600">
                  Uploaded
                </th>
              </tr>
            </thead>
            <tbody>
              {data.data.map((doc) => (
                <DocumentRow
                  key={doc.id}
                  doc={doc}
                  expanded={expanded === doc.id}
                  onToggle={() =>
                    setExpanded(expanded === doc.id ? null : doc.id)
                  }
                />
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Pagination */}
      {data && data.pagination.total_pages > 1 && (
        <div className="flex items-center justify-center gap-2">
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            className="px-3 py-1.5 text-sm border border-slate-300 rounded-lg disabled:opacity-40 hover:bg-slate-50 transition-colors"
          >
            Previous
          </button>
          <span className="text-sm text-slate-600">
            Page {page} of {data.pagination.total_pages}
          </span>
          <button
            onClick={() =>
              setPage((p) => Math.min(data.pagination.total_pages, p + 1))
            }
            disabled={page === data.pagination.total_pages}
            className="px-3 py-1.5 text-sm border border-slate-300 rounded-lg disabled:opacity-40 hover:bg-slate-50 transition-colors"
          >
            Next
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
}: {
  doc: DocumentResponse;
  expanded: boolean;
  onToggle: () => void;
}) {
  return (
    <>
      <tr
        className="border-b border-slate-100 hover:bg-slate-50 cursor-pointer transition-colors"
        onClick={onToggle}
      >
        <td className="px-4 py-3">
          <div className="flex items-center gap-2">
            <svg
              className={`w-4 h-4 text-slate-400 transition-transform ${expanded ? "rotate-90" : ""}`}
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path strokeLinecap="round" strokeLinejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
            </svg>
            <span className="font-medium text-slate-900 truncate max-w-[200px]">
              {doc.original_filename || doc.s3_key.split("/").pop()}
            </span>
          </div>
        </td>
        <td className="px-4 py-3 text-slate-600">
          {doc.document_type
            ? DOC_TYPE_LABELS[doc.document_type] || doc.document_type.replace(/_/g, " ")
            : "-"}
        </td>
        <td className="px-4 py-3">
          <StatusBadge status={doc.status} />
        </td>
        <td className="px-4 py-3 text-slate-600">
          {formatBytes(doc.file_size_bytes)}
        </td>
        <td className="px-4 py-3 text-slate-500 text-xs">
          {formatDate(doc.created_at)}
        </td>
      </tr>
      {expanded && (
        <tr className="bg-slate-50">
          <td colSpan={5} className="px-4 py-4">
            <div className="grid grid-cols-2 gap-x-8 gap-y-2 text-xs max-w-lg">
              <Detail label="Document ID" value={doc.id} />
              <Detail label="Source" value={doc.source} />
              <Detail label="MIME type" value={doc.mime_type} />
              <Detail label="Status message" value={doc.status_message || "-"} />
              <Detail
                label="Quality score"
                value={
                  doc.image_quality_score !== null
                    ? `${doc.image_quality_score.toFixed(2)} (${doc.quality_check_passed ? "pass" : "fail"})`
                    : "-"
                }
              />
              <Detail label="Retry count" value={String(doc.retry_count)} />
              <Detail label="Batch ID" value={doc.batch_id || "-"} />
              <Detail label="Updated" value={formatDate(doc.updated_at)} />
            </div>
          </td>
        </tr>
      )}
    </>
  );
}

function Detail({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <span className="text-slate-500">{label}:</span>{" "}
      <span className="text-slate-700 font-mono break-all">{value}</span>
    </div>
  );
}
