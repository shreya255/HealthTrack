import csv
import io


def _safe_cell(value) -> str:
    text = str(value)
    # Spreadsheet apps run cells starting with these characters as formulas.
    if text[:1] in ("=", "+", "-", "@"):
        return f"'{text}"
    return text


def symptoms_to_csv(symptoms: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_ALL)
    writer.writerow(["Timestamp (UTC)", "Symptom", "Severity (1-10)"])
    for symptom in symptoms:
        writer.writerow([_safe_cell(symptom["timestamp"]), _safe_cell(symptom["description"]), symptom["severity"]])
    return buffer.getvalue()
