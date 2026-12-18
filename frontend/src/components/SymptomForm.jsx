import { useState } from "react";
import { createSymptom } from "../services/api";
import { SEVERITY_SCALE, severityLabel } from "../severity";

const MAX_DESCRIPTION_LENGTH = 500;

function validate(description, severity) {
  const errors = {};
  const trimmedDescription = description.trim();
  if (!trimmedDescription) {
    errors.description = "Describe the symptom before saving.";
  } else if (trimmedDescription.length > MAX_DESCRIPTION_LENGTH) {
    errors.description = `Keep the description to ${MAX_DESCRIPTION_LENGTH} characters or fewer.`;
  }
  if (severity === null) {
    errors.severity = "Choose a severity from 1 to 10.";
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
      const result = await createSymptom({ patient_id: patientId, description: description.trim(), severity });
      setDescription("");
      setSeverity(null);
      setSuccessMessage("Symptom saved to the record.");
      onSaved(result.symptom);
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
    <form onSubmit={handleSubmit} noValidate className="space-y-6">
      <div>
        <label htmlFor="symptom-description" className="block font-bold">
          What are you experiencing?
        </label>
        <textarea
          id="symptom-description"
          rows={4}
          value={description}
          onChange={handleDescriptionChange}
          maxLength={MAX_DESCRIPTION_LENGTH}
          disabled={isSubmitting}
          placeholder="For example: headache since morning, worse when standing"
          aria-invalid={Boolean(fieldErrors.description)}
          aria-describedby="description-help"
          className="mt-2 block w-full resize-y rounded border border-rule bg-white px-3 py-2 text-[15px] leading-relaxed placeholder:text-ink-muted/70 focus:border-brand focus:ring-2 focus:ring-brand/25 focus:outline-none disabled:bg-paper aria-invalid:border-[#a0323e]"
        />
        <div id="description-help" className="mt-1 flex justify-between gap-2 text-sm">
          <span className="text-[#92102b]">{fieldErrors.description}</span>
          <span className="shrink-0 text-ink-muted tabular-nums">
            {description.length}/{MAX_DESCRIPTION_LENGTH}
          </span>
        </div>
      </div>

      <fieldset disabled={isSubmitting} aria-describedby="severity-help">
        <legend className="font-bold">How severe is it?</legend>
        <div className="mt-2 grid grid-cols-10 overflow-hidden rounded border border-rule">
          {SEVERITY_SCALE.map((step) => (
            <label key={step.value} className="cursor-pointer">
              <input
                type="radio"
                name="severity"
                value={step.value}
                checked={severity === step.value}
                onChange={() => handleSeverityChange(step.value)}
                className="peer sr-only"
              />
              <span
                style={{ backgroundColor: step.fill, color: step.text }}
                className="flex h-11 items-center justify-center text-[15px] transition-shadow duration-150 peer-checked:relative peer-checked:z-10 peer-checked:font-bold peer-checked:shadow-[inset_0_0_0_3px_currentColor] peer-focus-visible:outline-2 peer-focus-visible:outline-current peer-focus-visible:[outline-offset:-7px] hover:brightness-95"
              >
                {step.value}
              </span>
            </label>
          ))}
        </div>
        <div className="mt-1.5 flex justify-between text-sm text-ink-muted">
          <span>Mild</span>
          <span className="font-bold text-ink" aria-live="polite">
            {severity !== null && `${severity} of 10, ${severityLabel(severity)}`}
          </span>
          <span>Severe</span>
        </div>
        <p id="severity-help" className="mt-1 text-sm text-[#92102b]">
          {fieldErrors.severity}
        </p>
      </fieldset>

      <div className="space-y-3">
        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded bg-ink px-4 py-2.5 font-bold text-white hover:bg-brand-strong focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSubmitting ? "Saving…" : "Save symptom"}
        </button>
        {successMessage && (
          <p role="status" className="border-l-4 border-brand bg-brand/5 px-3 py-2 text-sm motion-safe:animate-fade-in">
            {successMessage}
          </p>
        )}
        {submitError && (
          <p
            role="alert"
            className="border-l-4 border-[#a0323e] bg-[#ffeaea] px-3 py-2 text-sm motion-safe:animate-fade-in"
          >
            {submitError}
          </p>
        )}
      </div>
    </form>
  );
}
