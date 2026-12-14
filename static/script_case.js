// Fill in the template placeholders with this AWB's details, so the agent sees the real message
function fillPlaceholders(text, form) {
  return (text || "")
    .replaceAll("{awb_number}", form.dataset.awbNumber || "")
    .replaceAll("{arrival_date}", form.dataset.arrivalDate || "");
}

async function loadTemplate(templateId) {
  const res = await fetch(`/api/template/${templateId}`);
  const data = await res.json();
  if (data.error) return;

  const form = document.querySelector(".send-form");
  document.getElementById("subject").value = fillPlaceholders(data.subject, form);
  document.getElementById("body").value = fillPlaceholders(data.body, form);
}

document.addEventListener("DOMContentLoaded", () => {
  const templateSelect = document.getElementById("template_id");
  if (!templateSelect) return;

  loadTemplate(templateSelect.value);

  templateSelect.addEventListener("change", () => {
    loadTemplate(templateSelect.value);
  });
});
