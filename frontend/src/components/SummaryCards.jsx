function Stat({ label, value, unit }) {
  return (
    <div className="py-4 sm:px-5 sm:first:pl-0">
      <dt className="text-sm text-ink-muted">{label}</dt>
      {/* Keyed by value so a changed number replays its entrance. */}
      <dd key={value} className="mt-1 text-[1.75rem] leading-none font-bold motion-safe:animate-value-in">
        {value}
        {unit && <span className="ml-1 text-base font-normal text-ink-muted">{unit}</span>}
      </dd>
    </div>
  );
}

export default function SummaryCards({ summary }) {
  const hasRecentEntries = summary.average_severity_30d !== null;

  return (
    <dl className="grid divide-y divide-rule border-y border-rule sm:grid-cols-3 sm:divide-x sm:divide-y-0">
      <Stat label="Entries recorded" value={summary.total_logs} />
      <Stat
        label="Average severity, 30 days"
        value={hasRecentEntries ? summary.average_severity_30d.toFixed(1) : "None"}
        unit={hasRecentEntries ? "of 10" : ""}
      />
      <Stat
        label="Highest severity, 30 days"
        value={hasRecentEntries ? summary.max_severity_30d : "None"}
        unit={hasRecentEntries ? "of 10" : ""}
      />
    </dl>
  );
}
