import { api } from "./api.js";
import { el, clear, formatSize } from "./dom.js";
import { showModal } from "./modal.js";

/**
 * Abre un explorador de archivos del propio servidor (la computadora
 * del usuario) para elegir un archivo o una carpeta, SIN subir bytes
 * al backend -- solo se transmite la ruta elegida. Así se mantiene el
 * principio de la app: nunca copiar videos/PDFs, solo referenciarlos.
 *
 * mode: "file" (elegir un archivo, opcionalmente solo de medios) o
 *       "folder" (elegir una carpeta destino).
 */
export function browseServerFiles({ mode = "file", mediaOnly = false, title = "Elegir archivo" } = {}) {
  return new Promise((resolve) => {
    const pathLabel = el("div", { class: "file-browser-path" }, "Cargando…");
    const list = el("div", { class: "file-browser-list" });
    const pickFolderButton = el(
      "button",
      { class: "btn btn-primary", style: "display:none;", onclick: () => pickCurrentFolder() },
      "Elegir esta carpeta"
    );

    const content = el("div", {}, [
      el("h3", {}, title),
      pathLabel,
      list,
      el("div", { class: "modal-actions" }, [
        el("button", { class: "btn", onclick: () => { close(); resolve(null); } }, "Cancelar"),
        ...(mode === "folder" ? [pickFolderButton] : []),
      ]),
    ]);

    const { close } = showModal(content, { onClose: () => resolve(null) });
    if (mode === "folder") pickFolderButton.style.display = "";

    let currentPath = null;

    function pickCurrentFolder() {
      close();
      resolve({ path: currentPath });
    }

    async function load(path) {
      pathLabel.textContent = "Cargando…";
      clear(list);
      try {
        const data = await api.browseFiles(path);
        currentPath = data.current_path;
        pathLabel.textContent = data.current_path;

        if (data.parent_path) {
          list.appendChild(
            el("div", { class: "file-browser-item", onclick: () => load(data.parent_path) }, "⬅️  .. (subir un nivel)")
          );
        }
        for (const dir of data.directories) {
          list.appendChild(
            el("div", { class: "file-browser-item", onclick: () => load(dir.path) }, `📁  ${dir.name}`)
          );
        }
        if (mode === "file") {
          for (const file of data.files) {
            const disabled = mediaOnly && !file.is_media;
            const item = el(
              "div",
              {
                class: `file-browser-item${disabled ? " disabled" : ""}`,
                onclick: disabled
                  ? null
                  : () => {
                      close();
                      resolve({ path: file.path, filename: file.name });
                    },
              },
              `📄  ${file.name}  ·  ${formatSize(file.size)}`
            );
            list.appendChild(item);
          }
        }
      } catch (err) {
        pathLabel.textContent = `Error: ${err.message}`;
      }
    }

    load(null);
  });
}
