const dateTimeFormat = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });

function severityLevel(severity) {
  if (severity <= 3) {
    return { label: "Mild", className: "bg-emerald-50 text-emerald-800 ring-emerald-200" };
  }
  if (severity <= 6) {
    return { label: "Moderate", className: "bg-amber-50 text-amber-800 ring-amber-200" };
  }
  return { label: "Severe", className: "bg-rose-50 text-rose-800 ring-rose-200" };
}

export default function SymptomTable({ symptoms }) {
  if (symptoms.length === 0) {
    return (
      <p className="rounded-md border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-600">
        No symptoms recorded yet. Entries you save with the form will appear here.
      </p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="sr-only">Symptom history, oldest first</caption>
        <thead className="border-b border-slate-200 text-xs text-slate-500 uppercase">
          <tr>
            <th scope="col" className="py-2 pr-4 font-medium sm:whitespace-nowrap">Date and time</th>
            <th scope="col" className="py-2 pr-4 font-medium">Symptom</th>
            <th scope="col" className="py-2 font-medium">Severity</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {symptoms.map((symptom) => {
            const level = severityLevel(symptom.severity);
            return (
              <tr key={symptom.id}>
                <td className="py-2.5 pr-4 align-top text-slate-600 sm:whitespace-nowrap">
                  {dateTimeFormat.format(new Date(symptom.timestamp))}
                </td>
                <td className="py-2.5 pr-4 align-top break-words whitespace-pre-wrap text-slate-800">
                  {symptom.description}
                </td>
                <td className="py-2.5 align-top whitespace-nowrap">
                  <span className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium ring-1 ${level.className}`}>
                    <span className="tabular-nums">{symptom.severity}/10</span>
                    <span className="hidden sm:inline">· {level.label}</span>
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
