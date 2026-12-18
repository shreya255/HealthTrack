import { useState } from "react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { severityColor } from "../severity";

const INK = "#16292d";
const INK_MUTED = "#56686c";
const RULE = "#d6dedd";
const RANGE_OPTIONS = [7, 14, 30];
const prefersReducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

// Trend days are UTC calendar dates, so format them in UTC to avoid the
// browser's timezone shifting a label to the previous day.
const shortDate = new Intl.DateTimeFormat(undefined, { month: "short", day: "numeric", timeZone: "UTC" });
const longDate = new Intl.DateTimeFormat(undefined, {
  weekday: "long",
  day: "numeric",
  month: "long",
  timeZone: "UTC",
});

function toUtcDate(day) {
  return new Date(`${day}T00:00:00Z`);
}

function pluralEntries(count) {
  return `${count} ${count === 1 ? "entry" : "entries"}`;
}

// Each point is filled with the severity scale colour of its daily average.
function SeverityDot({ cx, cy, payload, r = 6 }) {
  if (payload.average_severity === null || cx === undefined) {
    return null;
  }
  return (
    <circle cx={cx} cy={cy} r={r} fill={severityColor(payload.average_severity).fill} stroke={INK} strokeWidth={1.5} />
  );
}

function ChartTooltip({ active, payload }) {
  if (!active || !payload?.length) {
    return null;
  }
  const { day, average_severity: average, entry_count: count } = payload[0].payload;
  return (
    <div className="rounded border border-rule bg-white px-3 py-2 text-sm shadow-sm">
      <p className="font-bold">{longDate.format(toUtcDate(day))}</p>
      <p className="text-ink-muted">
        {average === null ? "Nothing recorded" : `Average ${average.toFixed(1)} from ${pluralEntries(count)}`}
      </p>
    </div>
  );
}

export function WeeklyInsight({ summary }) {
  if (summary.entries_7d === 0) {
    return <p className="text-ink-muted">Nothing recorded in the last 7 days.</p>;
  }
  return (
    <p>
      Your average recorded severity over the last 7 days was{" "}
      <strong className="font-bold">{summary.average_severity_7d.toFixed(1)}</strong>, from{" "}
      {pluralEntries(summary.entries_7d)}.
    </p>
  );
}

function RangeToggle({ value, onChange }) {
  return (
    <div role="group" aria-label="Chart range" className="inline-flex rounded border border-rule p-0.5 text-sm">
      {RANGE_OPTIONS.map((option) => (
        <button
          key={option}
          type="button"
          aria-pressed={value === option}
          onClick={() => onChange(option)}
          className="rounded-sm px-2.5 py-1 text-ink-muted transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-brand aria-pressed:bg-ink aria-pressed:font-bold aria-pressed:text-white"
        >
          {option} days
        </button>
      ))}
    </div>
  );
}

export default function SeverityChart({ days }) {
  const [rangeDays, setRangeDays] = useState(30);
  // The API always returns 30 days; shorter ranges are the most recent slice.
  const visibleDays = days.slice(-rangeDays);
  const hasEntries = visibleDays.some((day) => day.entry_count > 0);

  return (
    <figure>
      <div className="mb-2 flex justify-end">
        <RangeToggle value={rangeDays} onChange={setRangeDays} />
      </div>
      {hasEntries ? (
        <div
          className="h-64"
          role="img"
          aria-label={`Line chart of daily average symptom severity over the last ${rangeDays} days`}
        >
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={visibleDays} margin={{ top: 10, right: 10, bottom: 0, left: -24 }}>
              <CartesianGrid stroke={RULE} strokeDasharray="2 4" vertical={false} />
              <XAxis
                dataKey="day"
                tickFormatter={(day) => shortDate.format(toUtcDate(day))}
                tick={{ fontSize: 12, fill: INK_MUTED }}
                tickLine={false}
                axisLine={{ stroke: INK }}
                minTickGap={28}
              />
              <YAxis
                domain={[1, 10]}
                ticks={[1, 4, 7, 10]}
                allowDecimals={false}
                tick={{ fontSize: 12, fill: INK_MUTED }}
                tickLine={false}
                axisLine={false}
              />
              <Tooltip content={<ChartTooltip />} cursor={{ stroke: INK_MUTED, strokeDasharray: "3 3" }} />
              {/* connectNulls is off so days without entries show as gaps, not as zero. */}
              <Line
                type="linear"
                dataKey="average_severity"
                stroke={INK_MUTED}
                strokeWidth={2}
                dot={<SeverityDot />}
                activeDot={<SeverityDot r={8} />}
                connectNulls={false}
                isAnimationActive={!prefersReducedMotion}
                animationDuration={600}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <p className="border-y border-dashed border-rule py-10 text-center text-ink-muted">
          Nothing recorded in the last {rangeDays} days. Saved entries are plotted here as daily averages.
        </p>
      )}
      <figcaption className="mt-2 text-sm text-ink-muted">
        Each point is the average of that day's entries (UTC dates). Gaps are days with nothing recorded.
      </figcaption>
    </figure>
  );
}
