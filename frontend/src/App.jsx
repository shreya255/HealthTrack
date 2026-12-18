import { useEffect, useState } from "react";
import { Activity, Download } from "lucide-react";
import SeverityChart, { WeeklyInsight } from "./components/SeverityChart";
import SummaryCards from "./components/SummaryCards";
import SymptomForm from "./components/SymptomForm";
import SymptomTable from "./components/SymptomTable";
import { fetchSymptoms, fetchTrends } from "./services/api";
import { downloadSymptomsCsv } from "./services/exportCsv";

const PATIENT_ID_PATTERN = /^[A-Za-z0-9_-]{1,20}$/;
const DEMO_PATIENT_IDS = ["P001", "P002"];

function RecordSection({ title, action, children }) {
  return (
    <section className="pt-8">
      <div className="mb-3 flex items-center justify-between gap-3">
        <h3 className="text-lg font-bold">{title}</h3>
        {action}
      </div>
      {children}
    </section>
  );
}

function Placeholder({ status, lines = 3 }) {
  if (status === "error") {
    return <p className="py-6 text-ink-muted">Not available until the record loads.</p>;
  }
  return (
    <div className="space-y-3 py-4" aria-label="Loading">
      {Array.from({ length: lines }, (_, index) => (
        <div
          key={index}
          className="h-4 rounded bg-paper motion-safe:animate-pulse"
          style={{ width: `${90 - index * 15}%` }}
        />
      ))}
    </div>
  );
}

export default function App() {
  const [patientId, setPatientId] = useState("P001");
  const [patientInput, setPatientInput] = useState("P001");
  const [patientInputError, setPatientInputError] = useState("");
  const [dashboard, setDashboard] = useState({ patientId: null, symptoms: [], trends: null });
  const [loadStatus, setLoadStatus] = useState("loading");
  const [reloadCount, setReloadCount] = useState(0);
  const [lastSavedId, setLastSavedId] = useState(null);

  useEffect(() => {
    // Aborting on cleanup means a slow response for a previous patient can
    // never overwrite the data of the patient now selected.
    const controller = new AbortController();
    setLoadStatus("loading");
    Promise.all([fetchSymptoms(patientId, controller.signal), fetchTrends(patientId, controller.signal)])
      .then(([symptoms, trends]) => {
        setDashboard({ patientId, symptoms, trends });
        setLoadStatus("ready");
      })
      .catch((error) => {
        if (error.name !== "AbortError") {
          setLoadStatus("error");
        }
      });
    return () => controller.abort();
  }, [patientId, reloadCount]);

  function reloadDashboard() {
    setReloadCount((count) => count + 1);
  }

  function handleSymptomSaved(symptom) {
    setLastSavedId(symptom.id);
    reloadDashboard();
  }

  function openPatient(nextPatientId) {
    setLastSavedId(null);
    setPatientInput(nextPatientId);
    setPatientInputError("");
    setPatientId(nextPatientId);
  }

  function handlePatientSubmit(event) {
    event.preventDefault();
    const nextPatientId = patientInput.trim();
    if (!PATIENT_ID_PATTERN.test(nextPatientId)) {
      setPatientInputError("Use 1–20 letters, numbers, hyphens or underscores.");
      return;
    }
    openPatient(nextPatientId);
  }

  // Only show data that belongs to the selected patient.
  const hasCurrentData = dashboard.patientId === patientId;
  const canExport = hasCurrentData && dashboard.symptoms.length > 0;

  return (
    <div className="min-h-screen">
      <header className="border-b border-rule bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-baseline gap-3">
            <p className="flex items-center gap-1.5 text-lg font-bold text-brand-strong">
              <Activity className="h-5 w-5 self-center" aria-hidden="true" />
              <span>HealthTrack</span>
            </p>
            <p className="hidden text-sm text-ink-muted md:block">A symptom diary you can share with your care team.</p>
          </div>

          <form onSubmit={handlePatientSubmit} noValidate className="flex flex-wrap items-center gap-2">
            <label htmlFor="patient-id" className="text-sm text-ink-muted">
              Patient ID
            </label>
            <input
              id="patient-id"
              list="demo-patients"
              value={patientInput}
              onChange={(event) => setPatientInput(event.target.value)}
              aria-invalid={Boolean(patientInputError)}
              aria-describedby="patient-id-error"
              className="w-28 rounded border border-rule px-2.5 py-1.5 font-bold focus:border-brand focus:ring-2 focus:ring-brand/25 focus:outline-none aria-invalid:border-[#a0323e]"
            />
            <datalist id="demo-patients">
              {DEMO_PATIENT_IDS.map((id) => (
                <option key={id} value={id} />
              ))}
            </datalist>
            <button
              type="submit"
              className="rounded border border-ink px-3 py-1.5 text-sm font-bold hover:bg-paper focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            >
              Open record
            </button>
            <span className="ml-1 flex gap-1" role="group" aria-label="Demo patients">
              {DEMO_PATIENT_IDS.map((id) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={patientId === id}
                  onClick={() => openPatient(id)}
                  className="rounded px-2 py-1.5 text-sm text-ink-muted transition-colors hover:bg-paper hover:text-ink focus-visible:outline-2 focus-visible:outline-brand aria-pressed:bg-brand/10 aria-pressed:font-bold aria-pressed:text-brand-strong"
                >
                  {id}
                </button>
              ))}
            </span>
            <p id="patient-id-error" className="w-full text-sm text-[#92102b] empty:hidden">
              {patientInputError}
            </p>
          </form>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl items-start gap-6 px-4 py-6 lg:grid-cols-[22rem_1fr] lg:py-8">
        <aside className="rounded-md border border-rule bg-white p-5 shadow-sm lg:sticky lg:top-6">
          <h2 className="text-lg font-bold">Log a symptom</h2>
          <p className="mb-5 text-sm text-ink-muted">
            Adds an entry to <span className="font-bold text-ink">{patientId}</span>&apos;s record, dated now.
          </p>
          <SymptomForm key={patientId} patientId={patientId} onSaved={handleSymptomSaved} />
        </aside>

        <article
          key={patientId}
          className="rounded-md border border-rule bg-white px-5 pt-5 pb-6 shadow-sm motion-safe:animate-fade-in sm:px-7"
        >
          <div className="flex flex-wrap items-end justify-between gap-3 pb-5">
            <div>
              <p className="text-sm text-ink-muted">Symptom record</p>
              <h1 className="text-[2rem] leading-tight font-bold">{patientId}</h1>
            </div>
            <p className="text-sm text-ink-muted" aria-live="polite">
              {loadStatus === "loading" && hasCurrentData ? "Updating…" : ""}
            </p>
          </div>

          {loadStatus === "error" && (
            <div
              role="alert"
              className="mb-5 flex flex-col gap-3 border-l-4 border-[#a0323e] bg-[#ffeaea] px-4 py-3 sm:flex-row sm:items-center sm:justify-between"
            >
              <span>Unable to load symptom history for {patientId}. Please check your connection and try again.</span>
              <button
                type="button"
                onClick={reloadDashboard}
                className="shrink-0 rounded border border-ink bg-white px-3 py-1.5 text-sm font-bold hover:bg-paper"
              >
                Retry
              </button>
            </div>
          )}

          {hasCurrentData ? (
            <SummaryCards summary={dashboard.trends.summary} />
          ) : (
            <Placeholder status={loadStatus} lines={2} />
          )}

          <RecordSection title="Severity over the last 30 days">
            {hasCurrentData ? (
              <div className="space-y-4">
                <WeeklyInsight summary={dashboard.trends.summary} />
                <SeverityChart days={dashboard.trends.days} />
              </div>
            ) : (
              <Placeholder status={loadStatus} />
            )}
          </RecordSection>

          <RecordSection
            title="History"
            action={
              canExport && (
                <button
                  type="button"
                  onClick={() => downloadSymptomsCsv(patientId, dashboard.symptoms)}
                  className="inline-flex items-center gap-1.5 rounded border border-rule px-3 py-1.5 text-sm font-bold hover:border-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
                >
                  <Download className="h-4 w-4" aria-hidden="true" />
                  Export CSV
                </button>
              )
            }
          >
            {hasCurrentData ? (
              <SymptomTable key={patientId} symptoms={dashboard.symptoms} highlightId={lastSavedId} />
            ) : (
              <Placeholder status={loadStatus} />
            )}
          </RecordSection>
        </article>
      </main>

      <footer className="mx-auto max-w-6xl px-4 pb-8 text-sm text-ink-muted">
        Demo application with fictional data. Patient IDs are labels, not logins, so do not enter real health
        information. HealthTrack records symptoms; it does not give medical advice.
      </footer>
    </div>
  );
}
