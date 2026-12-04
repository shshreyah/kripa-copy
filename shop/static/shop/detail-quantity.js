"use strict";

const quantity = document.querySelector("#pack-count");
const controls = document.querySelectorAll(".store-quantity [data-step]");

function updateButtons() {
  for (const control of controls) {
    control.disabled = Number(control.dataset.step) < 0
      ? quantity.valueAsNumber <= Number(quantity.min)
      : quantity.valueAsNumber >= Number(quantity.max);
  }
}

for (const control of controls) {
  control.hidden = false;
  control.addEventListener("click", () => {
    const current = quantity.valueAsNumber || Number(quantity.min);
    quantity.value = Math.max(Number(quantity.min), Math.min(Number(quantity.max), current + Number(control.dataset.step)));
    updateButtons();
  });
}
quantity.addEventListener("input", updateButtons);
updateButtons();
