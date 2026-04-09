const STATUS_STYLES: Record<string, string> = {
  uploaded: "bg-blue-50 text-blue-700",
  queued: "bg-yellow-50 text-yellow-700",
  quality_check: "bg-purple-50 text-purple-700",
  classifying: "bg-purple-50 text-purple-700",
  classified: "bg-purple-50 text-purple-700",
  extracting: "bg-orange-50 text-orange-700",
  validating: "bg-orange-50 text-orange-700",
  validated: "bg-teal-50 text-teal-700",
  storing: "bg-teal-50 text-teal-700",
  matching: "bg-teal-50 text-teal-700",
  completed: "bg-green-50 text-green-700",
  rejected: "bg-red-50 text-red-700",
  failed: "bg-red-50 text-red-700",
  exception: "bg-amber-50 text-amber-700",
};

export function StatusBadge({ status }: { status: string }) {
  const style = STATUS_STYLES[status] || "bg-slate-100 text-slate-600";
  return (
    <span
      className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${style}`}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}
