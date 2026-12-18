import { useEffect, useState } from "react";
import { Download, HeartPulse } from "lucide-react";
import SeverityChart from "./components/SeverityChart";
import SummaryCards from "./components/SummaryCards";
import SymptomForm from "./components/SymptomForm";
import SymptomTable from "./components/SymptomTable";
import { fetchSymptoms, fetchTrends } from "./services/api";
import { downloadSymptomsCsv } from "./services/exportCsv";

const PATIENT_ID_PATTERN = /^[A-Za-z0-9_-]{1,20}$/;
const DEMO_PATIENT_IDS = ["P001", "P002"];

function Card({ title, action, children, className = "" }) {
  return (
    <section className={`rounded-lg border border-slate-200 bg-white p-5 shadow-sm ${className}`}>
      <div className="mb-4 flex items-center justify-between gap-3">
        <h2 className="text-base font-semibold text-slate-800">{title}</h2>
        {action}
      </div>
      {children}
    </section>
  );
}

function LoadingText({ status }) {
  const message = status === "error" ? "Not available until the data loads." : "Loading…";
  return <p className="text-sm text-slate-500">{message}</p>;
}

export default function App() {
  const [patientId, setPatientId] = useState("P001");
  const [patientInput, setPatientInput] = useState("P001");
  const [patientInputError, setPatientInputError] = useState("");
  const [dashboard, setDashboard] = useState({ patientId: null, symptoms: [], trends: null });
  const [loadStatus, setLoadStatus] = useState("loading");
  const [reloadCount, setReloadCount] = useState(0);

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

  function handlePatientSubmit(event) {
    event.preventDefault();
    const nextPatientId = patientInput.trim();
    if (!PATIENT_ID_PATTERN.test(nextPatientId)) {
      setPatientInputError("Use 1–20 letters, numbers, hyphens or underscores.");
      return;
    }
    setPatientInputError("");
    setPatientId(nextPatientId);
  }

  // Only show data that belongs to the selected patient.
  const hasCurrentData = dashboard.patientId === patientId;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-col gap-4 px-4 py-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <HeartPulse className="h-6 w-6 text-teal-700" aria-hidden="true" />
              <h1 className="text-lg font-semibold">HealthTrack</h1>
            </div>
            <p className="mt-1 text-sm text-slate-600">
              Record symptoms, follow how their severity changes, and share your history with your care team.
            </p>
          </div>

          <form onSubmit={handlePatientSubmit} noValidate className="shrink-0">
            <label htmlFor="patient-id" className="block text-xs font-medium text-slate-600">
              Patient ID
            </label>
            <div className="mt-1 flex gap-2">
              <input
                id="patient-id"
                list="demo-patients"
                value={patientInput}
                onChange={(event) => setPatientInput(event.target.value)}
                aria-invalid={Boolean(patientInputError)}
                aria-describedby="patient-id-error"
                className="w-32 rounded-md border border-slate-300 px-3 py-1.5 text-sm focus:border-teal-600 focus:ring-2 focus:ring-teal-600/20 focus:outline-none aria-invalid:border-rose-400"
              />
              <datalist id="demo-patients">
                {DEMO_PATIENT_IDS.map((id) => (
                  <option key={id} value={id} />
                ))}
              </datalist>
              <button
                type="submit"
                className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:outline-none"
              >
                View
              </button>
            </div>
            <p id="patient-id-error" className="mt-1 text-xs text-rose-700">
              {patientInputError}
            </p>
          </form>
        </div>
      </header>

      <main className="mx-auto max-w-6xl space-y-6 px-4 py-6">
        {loadStatus === "error" && (
          <div role="alert" className="flex flex-col gap-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800 sm:flex-row sm:items-center sm:justify-between">
            <span>Unable to load symptom history for {patientId}. Please check your connection and try again.</span>
            <button
              type="button"
              onClick={reloadDashboard}
              className="shrink-0 rounded-md border border-rose-300 bg-white px-3 py-1.5 font-medium hover:bg-rose-100"
            >
              Retry
            </button>
          </div>
        )}

        {hasCurrentData && <SummaryCards summary={dashboard.trends.summary} />}

        <div className="grid gap-6 lg:grid-cols-3">
          <Card title={`New entry for ${patientId}`}>
            <SymptomForm key={patientId} patientId={patientId} onSaved={reloadDashboard} />
          </Card>

          <Card title="Severity trend" className="lg:col-span-2">
            {hasCurrentData ? <SeverityChart days={dashboard.trends.days} /> : <LoadingText status={loadStatus} />}
          </Card>
        </div>

        <Card
          title="Symptom history"
          action={
            hasCurrentData &&
            dashboard.symptoms.length > 0 && (
              <button
                type="button"
                onClick={() => downloadSymptomsCsv(patientId, dashboard.symptoms)}
                className="inline-flex items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium text-slate-700 hover:bg-slate-50 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:outline-none"
              >
                <Download className="h-4 w-4" aria-hidden="true" />
                Export CSV
              </button>
            )
          }
        >
          {hasCurrentData ? <SymptomTable symptoms={dashboard.symptoms} /> : <LoadingText status={loadStatus} />}
        </Card>
      </main>
    </div>
  );
}
