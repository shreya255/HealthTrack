const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(type, message, fieldErrors = []) {
    super(message);
    this.name = "ApiError";
    // "network": server unreachable, "validation": 422, "server": anything else.
    this.type = type;
    this.fieldErrors = fieldErrors;
  }
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, options);
  } catch (error) {
    if (error.name === "AbortError") {
      throw error;
    }
    throw new ApiError("network", "Could not reach the server.");
  }

  const body = await response.json().catch(() => null);
  if (response.ok) {
    return body;
  }
  if (response.status === 422) {
    throw new ApiError("validation", body?.detail ?? "Some values are invalid.", body?.errors ?? []);
  }
  throw new ApiError("server", "The server could not complete the request.");
}

export function fetchSymptoms(patientId, signal) {
  return request(`/api/patients/${encodeURIComponent(patientId)}/symptoms`, { signal });
}

export function fetchTrends(patientId, signal) {
  return request(`/api/patients/${encodeURIComponent(patientId)}/trends`, { signal });
}

export function createSymptom(symptom) {
  return request("/api/symptoms", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(symptom),
  });
}
