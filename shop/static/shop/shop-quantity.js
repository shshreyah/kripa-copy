"use strict";

const currency = new Intl.NumberFormat("en-NP", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
for (const form of document.querySelectorAll("[data-order-controls]")) {
  const input = form.querySelector('input[type="number"]');
  const summary = form.querySelector("[data-quantity-summary]");
  const packSize = Number(form.dataset.units);
  const packPrice = Number(form.dataset.price);
  const decrement = form.querySelector('[data-step="-1"]');
  const increment = form.querySelector('[data-step="1"]');

  function showQuantity() {
    const quantity = input.valueAsNumber;
    const valid = Number.isInteger(quantity) && input.validity.valid;
    decrement.disabled = valid && quantity <= Number(input.min);
    increment.disabled = valid && quantity >= Number(input.max);
    summary.hidden = !valid || (packSize === 1 && !packPrice);
    if (!valid) return;
    const pieces = packSize === 1 ? "" : `${(packSize * quantity).toLocaleString("en-NP")} pieces`;
    const price = packPrice ? `Subtotal NPR ${currency.format(packPrice * quantity / 100)}` : "";
    summary.textContent = [pieces, price].filter(Boolean).join(" · ");
  }

  form.querySelector(".shelf-presets").hidden = false;
  for (const button of [decrement, increment]) {
    button.hidden = false;
    button.addEventListener("click", () => {
      const current = input.valueAsNumber || Number(input.min);
      input.value = Math.max(Number(input.min), Math.min(Number(input.max), current + Number(button.dataset.step)));
      showQuantity();
    });
  }
  for (const button of form.querySelectorAll("[data-quantity]")) {
    button.addEventListener("click", () => {
      input.value = button.dataset.quantity;
      showQuantity();
    });
  }
  input.addEventListener("input", showQuantity);
  showQuantity();
}
