import { el, clear } from "../dom.js";
import { browseServerFiles } from "../fileBrowser.js";

const BLOCK_ICONS = {
  text: "📝", video: "🎬", pdf: "📕", image: "🖼️", file: "📎",
  code: "💻", link: "🔗", note: "🗒️", list: "📋",
};
const BLOCK_LABELS = {
  text: "Texto enriquecido", video: "Video", pdf: "PDF", image: "Imagen", file: "Archivo adjunto",
  code: "Código", link: "Enlace", note: "Nota", list: "Lista",
};

export const BLOCK_TYPES = Object.keys(BLOCK_ICONS);

/**
 * Crea el editor de UN bloque. `block` es mutado directamente al
 * editar (así el guardado de la lección solo tiene que leer el
 * arreglo de bloques completo). `callbacks`: onMoveUp, onMoveDown,
 * onDuplicate, onDelete.
 */
export function renderBlockEditor(block, callbacks) {
  const card = el("div", { class: "block-card" });
  const header = el("div", { class: "block-header" }, [
    el("span", {}, BLOCK_ICONS[block.type] || "📦"),
    el("span", { class: "block-type-label" }, BLOCK_LABELS[block.type] || block.type),
    el("button", { class: "btn-icon", onclick: () => callbacks.onMoveUp(block) }, "↑"),
    el("button", { class: "btn-icon", onclick: () => callbacks.onMoveDown(block) }, "↓"),
    el("button", { class: "btn-icon", onclick: () => callbacks.onDuplicate(block) }, "⧉"),
    el("button", { class: "btn-icon", onclick: () => callbacks.onDelete(block) }, "✕"),
  ]);
  card.appendChild(header);

  const body = el("div", { class: "block-body" });
  card.appendChild(body);

  const builder = BODY_BUILDERS[block.type];
  if (builder) builder(block, body);

  return card;
}

function fileField(block, body, { pickerTitle, mediaOnly }) {
  const pathInput = el("input", { type: "text", readonly: true, value: block.data.path || "", placeholder: "Ninguna ruta seleccionada" });
  const pickBtn = el("button", { class: "btn" }, "Seleccionar archivo…");
  pickBtn.addEventListener("click", async () => {
    const picked = await browseServerFiles({ mode: "file", mediaOnly, title: pickerTitle });
    if (picked) {
      block.data.path = picked.path;
      block.data.filename = picked.filename;
      pathInput.value = picked.path;
    }
  });
  body.appendChild(el("div", { class: "row" }, [pathInput, pickBtn]));
}

const BODY_BUILDERS = {
  text(block, body) {
    const heightRow = el("div", { class: "row mb-8" });
    heightRow.appendChild(el("label", { class: "field-label" }, "Alto del bloque:"));
    const heightInput = el("input", { type: "number", value: block.data.height || 200, style: "width:100px;", min: 80, max: 1200, step: 20 });
    heightInput.addEventListener("input", () => {
      block.data.height = parseInt(heightInput.value, 10) || 200;
      textarea.style.height = block.data.height + "px";
    });
    heightRow.appendChild(heightInput);
    body.appendChild(heightRow);

    const textarea = el("textarea", { class: "rich-text", placeholder: "Escribe el contenido de este bloque… (admite HTML simple)" });
    textarea.value = block.data.html || "";
    textarea.style.height = (block.data.height || 200) + "px";
    textarea.addEventListener("input", () => { block.data.html = textarea.value; });
    body.appendChild(textarea);
  },

  video(block, body) { fileField(block, body, { pickerTitle: "Elegir video", mediaOnly: true }); },
  pdf(block, body) { fileField(block, body, { pickerTitle: "Elegir PDF", mediaOnly: true }); },
  image(block, body) { fileField(block, body, { pickerTitle: "Elegir imagen", mediaOnly: true }); },
  file(block, body) { fileField(block, body, { pickerTitle: "Elegir archivo", mediaOnly: false }); },

  code(block, body) {
    const langRow = el("div", { class: "row mb-8" });
    langRow.appendChild(el("label", { class: "field-label" }, "Lenguaje:"));
    const langSelect = el(
      "select",
      { style: "max-width:180px;" },
      ["python", "javascript", "typescript", "java", "c", "cpp", "csharp", "html", "css", "sql", "bash", "otro"].map((lang) =>
        el("option", { value: lang, selected: lang === (block.data.language || "python") ? "selected" : null }, lang)
      )
    );
    langSelect.addEventListener("change", () => { block.data.language = langSelect.value; });
    langRow.appendChild(langSelect);
    body.appendChild(langRow);

    const codeArea = el("textarea", { class: "code-editor" });
    codeArea.value = block.data.code || "";
    codeArea.addEventListener("input", () => { block.data.code = codeArea.value; });
    body.appendChild(codeArea);
  },

  link(block, body) {
    const urlInput = el("input", { type: "text", placeholder: "https://…", value: block.data.url || "" });
    urlInput.addEventListener("input", () => { block.data.url = urlInput.value; });
    const labelInput = el("input", { type: "text", placeholder: "Texto a mostrar (opcional)", value: block.data.label || "" });
    labelInput.addEventListener("input", () => { block.data.label = labelInput.value; });
    body.appendChild(el("div", { class: "mb-8" }, [urlInput]));
    body.appendChild(el("div", {}, [labelInput]));
  },

  note(block, body) {
    const textarea = el("textarea", { placeholder: "Nota rápida…", style: "min-height:70px;" });
    textarea.value = block.data.text || "";
    textarea.addEventListener("input", () => { block.data.text = textarea.value; });
    body.appendChild(textarea);
  },

  list(block, body) {
    const orderedCheck = el("input", { type: "checkbox" });
    orderedCheck.checked = !!block.data.ordered;
    orderedCheck.addEventListener("change", () => { block.data.ordered = orderedCheck.checked; });
    const orderedLabel = el("label", { class: "row mb-8" }, [orderedCheck, " Lista numerada"]);
    body.appendChild(orderedLabel);

    const textarea = el("textarea", { placeholder: "Un elemento por línea…", style: "min-height:90px;" });
    textarea.value = (block.data.items || []).join("\n");
    textarea.addEventListener("input", () => {
      block.data.items = textarea.value.split("\n").filter((line) => line.trim());
    });
    body.appendChild(textarea);
  },
};
