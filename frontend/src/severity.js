// One hue, pale to deep, so a higher number always looks heavier. Each step
// has a text colour chosen to keep at least 4.5:1 contrast for the number.
export const SEVERITY_SCALE = [
  { value: 1, fill: "#ffeaea", text: "#16292d" },
  { value: 2, fill: "#f6d3d3", text: "#16292d" },
  { value: 3, fill: "#ecbcbc", text: "#16292d" },
  { value: 4, fill: "#e0a5a6", text: "#16292d" },
  { value: 5, fill: "#d48f90", text: "#16292d" },
  { value: 6, fill: "#c8787b", text: "#16292d" },
  { value: 7, fill: "#b3575c", text: "#ffffff" },
  { value: 8, fill: "#ae4b52", text: "#ffffff" },
  { value: 9, fill: "#a0323e", text: "#ffffff" },
  { value: 10, fill: "#92102b", text: "#ffffff" },
];

export function severityColor(severity) {
  const step = Math.min(10, Math.max(1, Math.round(severity)));
  return SEVERITY_SCALE[step - 1];
}

export function severityLabel(severity) {
  if (severity <= 3) {
    return "mild";
  }
  return severity <= 6 ? "moderate" : "severe";
}
