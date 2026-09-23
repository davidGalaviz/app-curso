import { el } from "./dom.js";

export function showModal(contentNode, { onClose } = {}) {
  const overlay = el("div", { class: "modal-overlay" });
  const modal = el("div", { class: "modal" }, [contentNode]);
  overlay.appendChild(modal);
  overlay.addEventListener("click", (event) => {
    if (event.target === overlay) close();
  });
  function close() {
    overlay.remove();
    if (onClose) onClose();
  }
  document.body.appendChild(overlay);
  return { close, modal };
}

export function confirmDialog(message, { title = "Confirmar", confirmLabel = "Confirmar", danger = false } = {}) {
  return new Promise((resolve) => {
    const content = el("div", {}, [
      el("h3", {}, title),
      el("p", {}, message),
      el("div", { class: "modal-actions" }, [
        el("button", { class: "btn", onclick: () => { close(); resolve(false); } }, "Cancelar"),
        el(
          "button",
          {
            class: danger ? "btn btn-danger" : "btn btn-primary",
            onclick: () => { close(); resolve(true); },
          },
          confirmLabel
        ),
      ]),
    ]);
    const { close } = showModal(content, { onClose: () => resolve(false) });
  });
}

export function promptDialog(message, { title = "Ingresar texto", initialValue = "", confirmLabel = "Aceptar" } = {}) {
  return new Promise((resolve) => {
    const input = el("input", { type: "text", value: initialValue });
    const content = el("div", {}, [
      el("h3", {}, title),
      el("p", {}, message),
      el("div", { class: "modal-field" }, [input]),
      el("div", { class: "modal-actions" }, [
        el("button", { class: "btn", onclick: () => { close(); resolve(null); } }, "Cancelar"),
        el("button", { class: "btn btn-primary", onclick: submit }, confirmLabel),
      ]),
    ]);
    function submit() {
      const value = input.value.trim();
      close();
      resolve(value || null);
    }
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") submit();
    });
    const { close } = showModal(content, { onClose: () => resolve(null) });
    setTimeout(() => input.focus(), 30);
  });
}

export function choiceDialog(message, choices, { title = "Elegir" } = {}) {
  // choices: [{label, value}]
  return new Promise((resolve) => {
    const buttons = choices.map((choice) =>
      el(
        "button",
        {
          class: "btn btn-primary",
          onclick: () => { close(); resolve(choice.value); },
        },
        choice.label
      )
    );
    const content = el("div", {}, [
      el("h3", {}, title),
      el("p", {}, message),
      el("div", { class: "modal-actions" }, [
        el("button", { class: "btn", onclick: () => { close(); resolve(null); } }, "Cancelar"),
        ...buttons,
      ]),
    ]);
    const { close } = showModal(content, { onClose: () => resolve(null) });
  });
}
