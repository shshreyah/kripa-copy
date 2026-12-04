"use strict";

const form = document.querySelector("#inquiry-form");
const result = document.querySelector("#inquiry-result");

function showResult(message, type) {
  result.classList.remove("success", "error");
  result.classList.add(type);
  result.textContent = message;
  result.focus();
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const submit = form.querySelector('button[type="submit"]');
  if (submit.disabled) return;
  submit.disabled = true;
  form.setAttribute("aria-busy", "true");
  result.textContent = "";
  for (const fieldError of form.querySelectorAll(".field-errors")) fieldError.textContent = "";
  for (const input of form.querySelectorAll('[aria-invalid="true"]')) {
    input.removeAttribute("aria-invalid");
    input.removeAttribute("aria-describedby");
  }
  try {
    const response = await fetch(form.action, {
      method: "POST",
      mode: "same-origin",
      credentials: "same-origin",
      headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
      body: new FormData(form),
    });
    if (!response.headers.get("Content-Type")?.includes("application/json")) {
      if (response.status === 403) {
        showResult("Your form session expired. Refresh the page and submit again.", "error");
        return;
      }
      throw new Error("Unexpected response");
    }
    const payload = await response.json();
    if (response.ok) {
      form.reset();
      form.elements.submission_id.value = payload.submission_id;
      showResult(payload.message, "success");
      return;
    }
    if (!payload.errors) throw new Error("Submission failed");
    const globalErrors = [];
    for (const [field, errors] of Object.entries(payload.errors)) {
      const message = errors.map((error) => error.message).join(" ");
      const target = document.getElementById(`error-${field}`);
      if (!target) {
        globalErrors.push(message);
        continue;
      }
      target.textContent = message;
      form.elements[field].setAttribute("aria-invalid", "true");
      form.elements[field].setAttribute("aria-describedby", target.id);
    }
    showResult(globalErrors.join(" ") || "Check the highlighted fields and submit again.", "error");
  } catch {
    showResult("We couldn’t confirm your inquiry. Please try again.", "error");
  } finally {
    submit.disabled = false;
    form.removeAttribute("aria-busy");
  }
});
