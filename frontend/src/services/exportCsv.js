function toCsvCell(value) {
  let text = String(value);
  // Spreadsheet apps run cells starting with these characters as formulas.
  if (/^[=+\-@]/.test(text)) {
    text = `'${text}`;
  }
  return `"${text.replaceAll('"', '""')}"`;
}

export function downloadSymptomsCsv(patientId, symptoms) {
  const header = ["Timestamp (UTC)", "Symptom", "Severity (1-10)"];
  const rows = symptoms.map((symptom) => [symptom.timestamp, symptom.description, symptom.severity]);
  const csv = [header, ...rows].map((row) => row.map(toCsvCell).join(",")).join("\r\n");

  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `healthtrack-${patientId}-symptoms.csv`;
  link.click();
  URL.revokeObjectURL(url);
}
