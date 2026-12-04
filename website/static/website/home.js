"use strict";

const mobileMenu = document.querySelector("#site-menu");
const menuButton = document.querySelector("#menu-toggle");
const mobileViewport = window.matchMedia("(max-width: 1050px)");

function setMenu(open) {
  mobileMenu.dataset.collapsed = String(mobileViewport.matches && !open);
  menuButton.setAttribute("aria-expanded", String(open));
}

function syncMenu() {
  menuButton.hidden = !mobileViewport.matches;
  setMenu(false);
}

syncMenu();
mobileViewport.addEventListener("change", syncMenu);
menuButton.addEventListener("click", () => setMenu(menuButton.getAttribute("aria-expanded") !== "true"));
mobileMenu.addEventListener("click", (event) => {
  if (event.target.closest('a[href^="#"]') && mobileViewport.matches) setMenu(false);
});
document.querySelector(".header").addEventListener("keydown", (event) => {
  if (event.key === "Escape" && menuButton.getAttribute("aria-expanded") === "true") {
    setMenu(false);
    menuButton.focus();
  }
});

const filters = document.querySelector("#catalog-filters");
const cards = [...document.querySelectorAll(".product-card")];

function filterCatalog(category) {
  for (const button of filters.querySelectorAll("[data-filter]")) {
    button.setAttribute("aria-pressed", String(button.dataset.filter === category));
  }
  let shown = 0;
  for (const card of cards) {
    card.hidden = category !== "all" && card.dataset.category !== category;
    if (!card.hidden) shown += 1;
  }
  document.querySelector("#empty-filter").hidden = shown > 0;
  document.querySelector("#filter-status").textContent = `${shown} ${shown === 1 ? "product" : "products"} shown.`;
}

if (cards.length) {
  filters.hidden = false;
  filters.addEventListener("click", (event) => {
    const filter = event.target.closest("[data-filter]");
    if (filter) filterCatalog(filter.dataset.filter);
  });
  for (const link of document.querySelectorAll("[data-footer-filter]")) {
    link.addEventListener("click", () => filterCatalog(link.dataset.footerFilter));
  }
}

const quoteData = JSON.parse(document.querySelector("#quote-data").textContent);
const form = document.querySelector("#inquiry-form");
const attachment = document.querySelector("#saved-estimate");
const result = document.querySelector("#inquiry-result");
const quoteFields = ["product_key", "gsm", "pages", "logo", "quantity", "estimate_unit", "estimate_total"];
const number = new Intl.NumberFormat("en-US");
const money = new Intl.NumberFormat("en-US", {
  style: "currency", currency: "NPR", currencyDisplay: "code",
});

function setAttachment(payload = {}, summary = "") {
  for (const key of quoteFields) form.elements[key].value = payload[key] ?? "";
  document.querySelector("#attached-summary").textContent = summary;
  attachment.hidden = !summary;
}

document.querySelector("#clear-estimate").addEventListener("click", () => {
  setAttachment();
  form.elements.order_details.focus({ preventScroll: true });
});
if (form.elements.product_key.value) {
  document.querySelector("#attached-summary").textContent =
    "An estimate is attached. Recalculate it above to update the product or quantity.";
  attachment.hidden = false;
}

function setupEstimator() {
  const panel = document.querySelector("#estimate-panel");
  if (!panel) return;
  const { products, rules, sliderMaximum } = quoteData;
  const productInput = document.querySelector("#quote-product");
  const gsmInput = document.querySelector("#quote-gsm");
  const pagesInput = document.querySelector("#quote-pages");
  const logoInput = document.querySelector("#quote-logo");
  const quantityInput = document.querySelector("#quote-quantity");
  const range = document.querySelector("#quote-slider");
  const unitOutput = document.querySelector("#quote-unit");
  const discountOutput = document.querySelector("#quote-discount");
  const totalOutput = document.querySelector("#quote-total");
  const apply = document.querySelector("#apply-estimate");

  function populateOptions(select, values, selected, unit) {
    select.replaceChildren(...values.map((value) => new Option(`${value} ${unit}`, value)));
    select.value = selected;
  }

  function calculate() {
    if (!quantityInput.value || !quantityInput.validity.valid) return null;
    const product = products[productInput.value];
    const quantity = quantityInput.valueAsNumber;
    const gsm = Number(gsmInput.value);
    const pages = Number(pagesInput.value);
    const logo = logoInput.checked;
    const [, discount] = rules.discountTiers.find(([minimum]) => quantity >= minimum);
    const subtotal = product.base_paisa
      + Math.max(0, gsm - product.gsm) * rules.gsmPaisa
      + (pages - product.pages[0]) * rules.pagePaisa
      + Number(logo) * rules.logoPaisa;
    const unit = Math.floor((subtotal * (100 - discount) + 50) / 100);
    return { product, quantity, gsm, pages, logo, discount, unit, total: unit * quantity };
  }

  function updateEstimate() {
    const quote = calculate();
    apply.disabled = !quote;
    unitOutput.textContent = quote ? money.format(quote.unit / 100) : "—";
    discountOutput.textContent = quote ? `${quote.discount}%` : "—";
    totalOutput.textContent = quote ? money.format(quote.total / 100) : "—";
  }

  function selectProduct() {
    const product = products[productInput.value];
    populateOptions(gsmInput, product.paper_options, product.gsm, "GSM");
    populateOptions(pagesInput, product.pages, product.pages[0], "pages");
    logoInput.checked = product.category === "custom";
    updateEstimate();
  }

  productInput.addEventListener("change", selectProduct);
  for (const field of [gsmInput, pagesInput, logoInput]) field.addEventListener("change", updateEstimate);
  range.addEventListener("input", () => {
    quantityInput.value = range.value;
    updateEstimate();
  });
  quantityInput.addEventListener("input", () => {
    if (quantityInput.validity.valid && quantityInput.value) {
      range.value = Math.min(quantityInput.valueAsNumber, sliderMaximum);
    }
    updateEstimate();
  });
  for (const link of document.querySelectorAll("[data-product]")) {
    link.addEventListener("click", () => {
      productInput.value = link.dataset.product;
      selectProduct();
      document.querySelector("#estimator-title").focus({ preventScroll: true });
    });
  }
  apply.addEventListener("click", () => {
    const quote = calculate();
    if (!quote) return;
    const { product, gsm, pages, logo, quantity, discount, unit, total } = quote;
    setAttachment({
      product_key: product.id, gsm, pages, logo: logo ? "true" : "false", quantity,
      estimate_unit: unit, estimate_total: total,
    }, [
      product.name,
      `${gsm} GSM · ${pages} pages · ${product.ruling} · Cover logo: ${logo ? "Yes" : "No"}`,
      `${number.format(quantity)} units · ${discount}% volume discount`,
      `${money.format(unit / 100)} per unit · ${money.format(total / 100)} estimated total`,
      "Excludes applicable taxes and delivery.",
    ].join("\n"));
    location.hash = "contact";
    form.elements.contact_name.focus({ preventScroll: true });
  });
  selectProduct();
  panel.hidden = false;
}

setupEstimator();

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
      setAttachment();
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
