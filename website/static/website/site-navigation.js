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

