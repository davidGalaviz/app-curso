import { api } from "../api.js";
import { el, clear } from "../dom.js";
import { confirmDialog } from "../modal.js";
import { notify } from "../toast.js";

const NODE_ICONS = { section: "📁", lesson: "📄", quiz: "❓" };
const NODE_LABELS = { section: "Sección", lesson: "Lección", quiz: "Quiz" };

export async function renderTrash(container) {
  const header = el("div", { class: "row" }, [
    el("h2", { class: "top-bar-title stretch" }, "🗑️  Papelera"),
    el("button", { class: "btn btn-danger", onclick: emptyTrash }, "Vaciar papelera"),
  ]);
  container.appendChild(header);
  container.appendChild(
    el("div", { class: "card-subtitle mt-16" }, "Los elementos eliminados desde el Modo Creador aparecen aquí antes de borrarse para siempre.")
  );

  const list = el("div", { class: "mt-16" });
  container.appendChild(list);

  async function refresh() {
    const entries = await api.listTrash();
    clear(list);
    if (!entries.length) {
      list.appendChild(el("div", { class: "empty-state" }, "La papelera está vacía."));
      return;
    }
    for (const entry of entries) list.appendChild(renderRow(entry));
  }

  function renderRow(entry) {
    return el("div", { class: "card row mb-8", style: "padding:14px 16px;" }, [
      el("span", { style: "font-size:18px;" }, NODE_ICONS[entry.node_type] || "📦"),
      el("div", { class: "stretch" }, [
        el("div", { class: "card-title" }, entry.title),
        el("div", { class: "card-subtitle" }, `${NODE_LABELS[entry.node_type] || entry.node_type} · ${entry.course_title}`),
      ]),
      el(
        "button",
        {
          class: "btn",
          onclick: async () => {
            await api.restoreTrash(entry.node_type, entry.item_id);
            notify(`«${entry.title}» restaurado`, "success");
            refresh();
          },
        },
        "↩ Restaurar"
      ),
      el(
        "button",
        {
          class: "btn btn-danger",
          onclick: async () => {
            const confirmed = await confirmDialog(`«${entry.title}» se borrará definitivamente y no podrá recuperarse. ¿Continuar?`, {
              title: "Eliminar para siempre",
              confirmLabel: "Eliminar para siempre",
              danger: true,
            });
            if (!confirmed) return;
            await api.purgeTrash(entry.node_type, entry.item_id);
            notify("Eliminado definitivamente", "info");
            refresh();
          },
        },
        "Eliminar para siempre"
      ),
    ]);
  }

  async function emptyTrash() {
    const confirmed = await confirmDialog("Se eliminarán definitivamente todos los elementos de la papelera. ¿Continuar?", {
      title: "Vaciar papelera",
      confirmLabel: "Vaciar papelera",
      danger: true,
    });
    if (!confirmed) return;
    const result = await api.emptyTrash();
    notify(`Papelera vaciada (${result.purged_count} elementos)`, "info");
    refresh();
  }

  await refresh();
}
