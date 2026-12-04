const printButton = document.querySelector("[data-print-invoice]");
printButton.hidden = false;
printButton.addEventListener("click", () => window.print());
