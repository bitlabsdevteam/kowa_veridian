const STATUS_CONFIG: Record<string, { bg: string; color: string; dot: string }> = {
  uploaded:     { bg: "var(--v-status-info-bg)",    color: "var(--v-status-info)",    dot: "var(--v-status-info)" },
  queued:       { bg: "var(--v-status-warning-bg)", color: "var(--v-status-warning)", dot: "var(--v-status-warning)" },
  quality_check:{ bg: "var(--v-status-purple-bg)",  color: "var(--v-status-purple)",  dot: "var(--v-status-purple)" },
  classifying:  { bg: "var(--v-status-purple-bg)",  color: "var(--v-status-purple)",  dot: "var(--v-status-purple)" },
  classified:   { bg: "var(--v-status-purple-bg)",  color: "var(--v-status-purple)",  dot: "var(--v-status-purple)" },
  extracting:   { bg: "var(--v-status-warning-bg)", color: "var(--v-status-warning)", dot: "var(--v-status-warning)" },
  validating:   { bg: "var(--v-status-warning-bg)", color: "var(--v-status-warning)", dot: "var(--v-status-warning)" },
  validated:    { bg: "var(--v-status-active-bg)",  color: "var(--v-status-active)",  dot: "var(--v-status-active)" },
  storing:      { bg: "var(--v-status-active-bg)",  color: "var(--v-status-active)",  dot: "var(--v-status-active)" },
  matching:     { bg: "var(--v-status-active-bg)",  color: "var(--v-status-active)",  dot: "var(--v-status-active)" },
  completed:    { bg: "var(--v-status-active-bg)",  color: "var(--v-status-active)",  dot: "var(--v-status-active)" },
  rejected:     { bg: "var(--v-status-error-bg)",   color: "var(--v-status-error)",   dot: "var(--v-status-error)" },
  failed:       { bg: "var(--v-status-error-bg)",   color: "var(--v-status-error)",   dot: "var(--v-status-error)" },
  exception:    { bg: "var(--v-status-warning-bg)", color: "var(--v-status-warning)", dot: "var(--v-status-warning)" },
};

const DEFAULT_CONFIG = { bg: "var(--v-border-light)", color: "var(--v-text-secondary)", dot: "var(--v-text-muted)" };

export function StatusBadge({ status }: { status: string }) {
  const cfg = STATUS_CONFIG[status] || DEFAULT_CONFIG;
  return (
    <span
      className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium tracking-wide"
      style={{ background: cfg.bg, color: cfg.color }}
    >
      <span
        className="w-1.5 h-1.5 rounded-full shrink-0"
        style={{ background: cfg.dot }}
      />
      {status.replace(/_/g, " ")}
    </span>
  );
}
