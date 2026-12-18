import { useState } from "react";
import { createSymptom } from "../services/api";

const MAX_DESCRIPTION_LENGTH = 500;
const SEVERITY_OPTIONS = Array.from({ length: 10 }, (_, index) => index + 1);

function validate(description, severity) {
  const errors = {};
  const trimmedDescription = description.trim();
  if (!trimmedDescription) {
    errors.description = "Please describe your symptom.";
  } else if (trimmedDescription.length > MAX_DESCRIPTION_LENGTH) {
    errors.description = `Please keep the description to ${MAX_DESCRIPTION_LENGTH} characters or fewer.`;
  }
  if (severity === null) {
    errors.severity = "Please choose a severity from 1 to 10.";
  }
  return errors;
}

function saveErrorMessage(error) {
  if (error.type === "network") {
    return "Unable to save your symptom. Please check your connection and try again.";
  }
  if (error.type === "validation") {
    const messages = error.fieldErrors.map((fieldError) => fieldError.message);
    return messages.length > 0 ? messages.join(" ") : error.message;
  }
  return "Something went wrong while saving your symptom. Please try again.";
}

export default function SymptomForm({ patientId, onSaved }) {
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState(null);
  const [fieldErrors, setFieldErrors] = useState({});
  const [submitError, setSubmitError] = useState("");
  const [successMessage, setSuccessMessage] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    if (isSubmitting) {
      return;
    }
    setSubmitError("");
    setSuccessMessage("");

    const errors = validate(description, severity);
    setFieldErrors(errors);
    if (Object.keys(errors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    try {
      await createSymptom({ patient_id: patientId, description: description.trim(), severity });
      setDescription("");
      setSeverity(null);
      setSuccessMessage("Symptom saved.");
      onSaved();
    } catch (error) {
      // The entered values are kept so the patient can retry without retyping.
      setSubmitError(saveErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  }

  function handleDescriptionChange(event) {
    setDescription(event.target.value);
    setSuccessMessage("");
  }

  function handleSeverityChange(value) {
    setSeverity(value);
    setSuccessMessage("");
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      <div>
        <label htmlFor="symptom-description" className="block text-sm font-medium text-slate-700">
          Symptom description
        </label>
        <textarea
          id="symptom-description"
          rows={4}
          value={description}
          onChange={handleDescriptionChange}
          maxLength={MAX_DESCRIPTION_LENGTH}
          disabled={isSubmitting}
          placeholder="e.g. Headache since morning, worse when standing"
          aria-invalid={Boolean(fieldErrors.description)}
          aria-describedby="description-help"
          className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm shadow-sm focus:border-teal-600 focus:ring-2 focus:ring-teal-600/20 focus:outline-none disabled:bg-slate-50 aria-invalid:border-rose-400"
        />
        <div id="description-help" className="mt-1 flex justify-between gap-2 text-xs">
          <span className="text-rose-700">{fieldErrors.description}</span>
          <span className="shrink-0 text-slate-500">
            {description.length}/{MAX_DESCRIPTION_LENGTH}
          </span>
        </div>
      </div>

      <fieldset disabled={isSubmitting} aria-describedby="severity-help">
        <legend className="text-sm font-medium text-slate-700">Severity</legend>
        <div className="mt-2 grid grid-cols-5 gap-2 sm:grid-cols-10">
          {SEVERITY_OPTIONS.map((value) => (
            <label key={value} className="cursor-pointer">
              <input
                type="radio"
                name="severity"
                value={value}
                checked={severity === value}
                onChange={() => handleSeverityChange(value)}
                className="peer sr-only"
              />
              <span className="flex h-9 items-center justify-center rounded-md border border-slate-300 text-sm text-slate-700 peer-checked:border-teal-700 peer-checked:bg-teal-700 peer-checked:text-white peer-focus-visible:ring-2 peer-focus-visible:ring-teal-600 peer-focus-visible:ring-offset-1 hover:border-teal-600">
                {value}
              </span>
            </label>
          ))}
        </div>
        <div className="mt-1 flex justify-between text-xs text-slate-500">
          <span>1 – Mild</span>
          <span>10 – Severe</span>
        </div>
        <p id="severity-help" className="mt-1 text-xs text-rose-700">
          {fieldErrors.severity}
        </p>
      </fieldset>

      <div className="space-y-3">
        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-md bg-teal-700 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-teal-800 focus-visible:ring-2 focus-visible:ring-teal-600 focus-visible:ring-offset-2 focus-visible:outline-none disabled:cursor-not-allowed disabled:bg-teal-700/60"
        >
          {isSubmitting ? "Saving…" : "Save symptom"}
        </button>
        {successMessage && (
          <p role="status" className="rounded-md bg-emerald-50 px-3 py-2 text-sm text-emerald-800">
            {successMessage}
          </p>
        )}
        {submitError && (
          <p role="alert" className="rounded-md bg-rose-50 px-3 py-2 text-sm text-rose-800">
            {submitError}
          </p>
        )}
      </div>
    </form>
  );
}
