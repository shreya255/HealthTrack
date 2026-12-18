import { useEffect, useRef, useState } from "react";
import { Search } from "lucide-react";
import { severityColor } from "../severity";

const dateFormat = new Intl.DateTimeFormat(undefined, {
  weekday: "short",
  day: "numeric",
  month: "short",
  year: "numeric",
});
const timeFormat = new Intl.DateTimeFormat(undefined, { timeStyle: "short" });

export default function SymptomTable({ symptoms, highlightId }) {
  const [query, setQuery] = useState("");
  const scrollRef = useRef(null);

  const normalizedQuery = query.trim().toLowerCase();
  const visibleSymptoms = normalizedQuery
    ? symptoms.filter((symptom) => symptom.description.toLowerCase().includes(normalizedQuery))
    : symptoms;

  // Newest entries are at the bottom, so keep the latest entry in view.
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [symptoms]);

  if (symptoms.length === 0) {
    return (
      <p className="border-y border-dashed border-rule py-10 text-center text-ink-muted">
        Nothing recorded for this patient yet. Entries saved with the form appear here, oldest first.
      </p>
    );
  }

  return (
    <div>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <label className="relative block w-full sm:w-72">
          <span className="sr-only">Search symptoms</span>
          <Search
            className="pointer-events-none absolute top-1/2 left-2.5 h-4 w-4 -translate-y-1/2 text-ink-muted"
            aria-hidden="true"
          />
          <input
            type="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search symptoms"
            className="w-full rounded border border-rule py-1.5 pr-3 pl-8 text-sm focus:border-brand focus:ring-2 focus:ring-brand/25 focus:outline-none"
          />
        </label>
        <p className="text-sm text-ink-muted" aria-live="polite">
          {normalizedQuery ? `Showing ${visibleSymptoms.length} of ${symptoms.length}` : `${symptoms.length} entries`}
        </p>
      </div>

      <div ref={scrollRef} className="max-h-[30rem] overflow-y-auto">
        <table className="w-full text-left">
          <caption className="sr-only">Symptom history, oldest first</caption>
          <thead className="sticky top-0 z-10 bg-white text-sm text-ink-muted">
            <tr className="border-b-2 border-ink">
              <th scope="col" className="py-2 pr-4 font-normal">
                Date and time
              </th>
              <th scope="col" className="py-2 pr-4 font-normal">
                Symptom
              </th>
              <th scope="col" className="py-2 text-right font-normal">
                Severity
              </th>
            </tr>
          </thead>
          <tbody>
            {visibleSymptoms.map((symptom, index) => {
              const recordedAt = new Date(symptom.timestamp);
              const day = dateFormat.format(recordedAt);
              const previous = visibleSymptoms[index - 1];
              const isFirstOfDay = !previous || dateFormat.format(new Date(previous.timestamp)) !== day;
              const color = severityColor(symptom.severity);
              const rowClasses = [
                isFirstOfDay ? "border-t border-rule" : "border-t border-rule/40",
                symptom.id === highlightId ? "motion-safe:animate-row-saved" : "",
              ].join(" ");
              return (
                <tr key={symptom.id} className={rowClasses}>
                  <td className="w-40 py-3 pr-4 align-top whitespace-nowrap">
                    {isFirstOfDay ? (
                      <span className="block font-bold">{day}</span>
                    ) : (
                      <span className="sr-only">{day}, </span>
                    )}
                    <span className="text-sm text-ink-muted">{timeFormat.format(recordedAt)}</span>
                  </td>
                  <td className="py-3 pr-4 align-top whitespace-pre-wrap wrap-anywhere">{symptom.description}</td>
                  <td className="py-3 text-right align-top">
                    <span
                      style={{ backgroundColor: color.fill, color: color.text }}
                      className="inline-flex h-7 min-w-9 items-center justify-center rounded px-2 font-bold"
                    >
                      {symptom.severity}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
        {visibleSymptoms.length === 0 && (
          <p className="py-8 text-center text-ink-muted">No entries match “{query.trim()}”.</p>
        )}
      </div>
    </div>
  );
}
