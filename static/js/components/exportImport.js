import { api } from "../api.js";
import { notify } from "../toast.js";
import { el } from "../dom.js";
import { showModal, choiceDialog } from "../modal.js";
import { browseServerFiles } from "../fileBrowser.js";

const SCOPE_LABELS = { course: "curso", section: "sección", lesson: "lección" };

function formatSize(bytes) {
  if (!bytes) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  let size = bytes;
  let i = 0;
  while (size >= 1024 && i < units.length - 1) {
    size /= 1024;
    i += 1;
  }
  return `${size.toFixed(i === 0 ? 0 : 1)} ${units[i]}`;
}

function busyModal(message) {
  const content = el("div", { style: "text-align:center; padding: 10px 0;" }, [
    el("h3", {}, message),
    el("div", { class: "text-muted" }, "Esto puede tardar un poco si hay archivos grandes…"),
  ]);
  return showModal(content);
}

export async function exportNodeFlow(scope, id, displayTitle) {
  let preflight;
  try {
    preflight = await api.exportPreflight(scope, id);
  } catch (err) {
    notify(`Error al preparar la exportación: ${err.message}`, "error");
    return;
  }

  const scopeLabel = SCOPE_LABELS[scope] || scope;
  const lines = [
    `Se exportará ${scopeLabel} «${displayTitle}».`,
    `Lecciones: ${preflight.lesson_count} · Quizzes: ${preflight.quiz_count}`,
    `Archivos multimedia encontrados: ${preflight.existing_file_count} (${formatSize(preflight.existing_size_bytes)})`,
  ];
  if (preflight.missing_files.length) {
    lines.push(`⚠️ ${preflight.missing_files.length} archivo(s) ya no están en su ruta original y se omitirán.`);
  }

  const format = await choiceDialog(lines.join("\n"), [
    { label: "Como archivo .zip", value: "zip" },
    { label: "Como carpeta", value: "folder" },
  ], { title: "Verificación antes de exportar" });
  if (!format) return;

  const destination = await browseServerFiles({ mode: "folder", title: "Elegir carpeta destino" });
  if (!destination) return;

  const { close } = busyModal(`Exportando «${displayTitle}»…`);
  try {
    const result = await api.exportNode(scope, id, { destination_dir: destination.path, as_zip: format === "zip" });
    close();
    notify(`«${result.title}» exportado`, "success");
    const warningsText = result.warnings.length ? `\n\nAvisos:\n- ${result.warnings.join("\n- ")}` : "";
    alert(`Guardado en:\n${result.output_path}\n\nArchivos multimedia incluidos: ${result.media_files_copied}${warningsText}`);
  } catch (err) {
    close();
    notify(`Error al exportar: ${err.message}`, "error");
  }
}

export async function importFlow(onImported) {
  const source = await browseServerFiles({ mode: "file", title: "Elegir paquete de curso (manifest.json dentro de una carpeta, o un .zip)" });
  if (!source) return;

  let preview;
  try {
    preview = await api.previewImport(source.path);
  } catch (err) {
    notify(`Error al leer el paquete: ${err.message}`, "error");
    return;
  }

  let targetCourseId = null;
  if (preview.scope !== "course") {
    const courses = await api.listCourses();
    if (!courses.length) {
      notify("Necesitas al menos un curso existente para importar contenido parcial", "error");
      return;
    }
    targetCourseId = await coursePickerDialog(
      courses,
      `Este paquete contiene ${SCOPE_LABELS[preview.scope]} «${preview.title}». ¿En qué curso quieres importarla?`
    );
    if (!targetCourseId) return;
  }

  const { close } = busyModal(`Importando «${preview.title}»…`);
  try {
    const result = await api.importPackage(source.path, targetCourseId);
    close();
    notify(`«${result.course_title}» importado`, "success");
    if (result.warnings.length) {
      alert(`Se importó con avisos:\n- ${result.warnings.join("\n- ")}`);
    }
    if (onImported) onImported(result);
  } catch (err) {
    close();
    notify(`Error al importar: ${err.message}`, "error");
  }
}

function coursePickerDialog(courses, message) {
  return new Promise((resolve) => {
    const select = el(
      "select",
      {},
      courses.map((c) => el("option", { value: c.id }, c.title))
    );
    const content = el("div", {}, [
      el("h3", {}, "Elegir curso destino"),
      el("p", {}, message),
      el("div", { class: "modal-field" }, [select]),
      el("div", { class: "modal-actions" }, [
        el("button", { class: "btn", onclick: () => { close(); resolve(null); } }, "Cancelar"),
        el("button", { class: "btn btn-primary", onclick: () => { close(); resolve(select.value); } }, "Importar aquí"),
      ]),
    ]);
    const { close } = showModal(content, { onClose: () => resolve(null) });
  });
}
