import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

const LINE_COLOR = "#0d9488";

// Trend days are UTC calendar dates, so format them in UTC to avoid the
// browser's timezone shifting a label to the previous day.
const shortDate = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
const longDate = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" });

function toUtcDate(day) {
  return new Date(`${day}T00:00:00Z`);
}

function ChartTooltip({ active, payload }) {
  if (!active || !payload?.length) {
    return null;
  }
  const { day, average_severity: average, entry_count: count } = payload[0].payload;
  return (
    <div className="rounded-md border border-slate-200 bg-white px-3 py-2 text-xs shadow-sm">
      <p className="font-medium text-slate-800">{longDate.format(toUtcDate(day))}</p>
      <p className="mt-0.5 text-slate-600">
        {average === null
          ? "No entries"
          : `Average severity ${average.toFixed(1)} · ${count} ${count === 1 ? "entry" : "entries"}`}
      </p>
    </div>
  );
}

export default function SeverityChart({ days }) {
  const hasEntries = days.some((day) => day.entry_count > 0);
  if (!hasEntries) {
    return (
      <p className="rounded-md border border-dashed border-slate-300 px-4 py-8 text-center text-sm text-slate-600">
        No symptoms recorded in the last 30 days. The trend will appear once entries are saved.
      </p>
    );
  }

  return (
    <figure>
      <div className="h-64" role="img" aria-label="Line chart of daily average symptom severity over the last 30 days">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={days} margin={{ top: 8, right: 12, bottom: 0, left: -20 }}>
            <CartesianGrid stroke="#e2e8f0" vertical={false} />
            <XAxis
              dataKey="day"
              tickFormatter={(day) => shortDate.format(toUtcDate(day))}
              tick={{ fontSize: 12, fill: "#64748b" }}
              tickLine={false}
              axisLine={{ stroke: "#cbd5e1" }}
              minTickGap={24}
            />
            <YAxis
              domain={[1, 10]}
              ticks={[1, 4, 7, 10]}
              allowDecimals={false}
              tick={{ fontSize: 12, fill: "#64748b" }}
              tickLine={false}
              axisLine={false}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ stroke: "#94a3b8", strokeDasharray: "3 3" }} />
            {/* connectNulls is off so days without entries show as gaps, not as zero. */}
            <Line
              type="linear"
              dataKey="average_severity"
              stroke={LINE_COLOR}
              strokeWidth={2}
              dot={{ r: 4, fill: LINE_COLOR, stroke: "#ffffff", strokeWidth: 2 }}
              activeDot={{ r: 6, stroke: "#ffffff", strokeWidth: 2 }}
              connectNulls={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <figcaption className="mt-2 text-xs text-slate-500">
        Average of all entries per day (UTC dates), on a 1–10 scale. Gaps are days with no entries.
      </figcaption>
    </figure>
  );
}
