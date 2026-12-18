import { useEffect, useState } from "react";
import { checkHealth } from "./services/api";

export default function App() {
  const [backendStatus, setBackendStatus] = useState("checking...");

  useEffect(() => {
    checkHealth()
      .then(() => setBackendStatus("connected"))
      .catch(() => setBackendStatus("unreachable"));
  }, []);

  return (
    <main className="min-h-screen bg-slate-50 p-8 text-slate-800">
      <h1 className="text-xl font-semibold">HealthTrack</h1>
      <p className="mt-2 text-sm">Backend status: {backendStatus}</p>
    </main>
  );
}
