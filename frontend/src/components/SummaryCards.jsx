function StatCard({ label, value, note }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white px-5 py-4 shadow-sm">
      <p className="text-sm text-slate-600">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900 tabular-nums">{value}</p>
      <p className="mt-0.5 text-xs text-slate-500">{note}</p>
    </div>
  );
}

export default function SummaryCards({ summary }) {
  const noRecentEntries = summary.average_severity_30d === null;
  const recentNote = noRecentEntries ? "No entries in the last 30 days" : "Last 30 days, out of 10";

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <StatCard label="Total symptom logs" value={summary.total_logs} note="All recorded entries" />
      <StatCard
        label="Average severity"
        value={noRecentEntries ? "—" : summary.average_severity_30d.toFixed(1)}
        note={recentNote}
      />
      <StatCard
        label="Highest severity"
        value={summary.max_severity_30d ?? "—"}
        note={recentNote}
      />
    </div>
  );
}
