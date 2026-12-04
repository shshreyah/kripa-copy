for (const fieldset of document.querySelectorAll("[data-line-set]")) {
    const total = fieldset.querySelector('input[name$="-TOTAL_FORMS"]');
    const limit = Number(fieldset.querySelector('input[name$="-MAX_NUM_FORMS"]').value);
    const rows = fieldset.querySelector("[data-line-rows]");
    const template = fieldset.querySelector("template");
    const button = fieldset.querySelector("[data-add-line]");

    button.hidden = false;
    button.disabled = Number(total.value) >= limit;
    button.addEventListener("click", () => {
        const index = Number(total.value);
        if (index >= limit) {
            return;
        }
        const fragment = template.content.cloneNode(true);
        for (const element of fragment.querySelectorAll("[id], [name], [for], [aria-describedby]")) {
            for (const attribute of ["id", "name", "for", "aria-describedby"]) {
                const value = element.getAttribute(attribute);
                if (value && value.includes("__prefix__")) {
                    element.setAttribute(attribute, value.replaceAll("__prefix__", String(index)));
                }
            }
        }
        const firstField = fragment.querySelector("select, input:not([type=hidden])");
        rows.append(fragment);
        total.value = index + 1;
        button.disabled = Number(total.value) >= limit;
        firstField?.focus();
    });
}
