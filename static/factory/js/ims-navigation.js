const navigation = document.getElementById("ims-navigation");
const navigationToggle = document.querySelector(".ims-nav-toggle");
const mobileLayout = window.matchMedia("(max-width: 760px)");

function setNavigationExpanded(expanded) {
    navigation.hidden = !expanded;
    navigationToggle.setAttribute("aria-expanded", String(expanded));
}

function updateNavigationLayout() {
    navigationToggle.hidden = !mobileLayout.matches;
    setNavigationExpanded(!mobileLayout.matches);
}

navigationToggle.addEventListener("click", () => setNavigationExpanded(navigation.hidden));
mobileLayout.addEventListener("change", updateNavigationLayout);
updateNavigationLayout();
