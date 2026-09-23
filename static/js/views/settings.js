import { api } from "../api.js";
import { el } from "../dom.js";
import { applyAccent, applyTheme } from "../theme.js";
import { notify } from "../toast.js";

const STUDY_MODE_LABELS = { cards: "🗂️  Tarjetas", article: "📄  Artículo", blocks: "🧱  Bloques" };

export async function renderSettings(container) {
  container.appendChild(el("h2", { class: "top-bar-title" }, "Configuración"));
  const settings = await api.getSettings();

  // --- Meta diaria ---
  container.appendChild(el("div", { class: "section-heading mt-16" }, "Meta de estudio"));
  const goalInput = el("input", { type: "number", value: settings.daily_goal_minutes, min: 5, max: 600, style: "width:100px;" });
  goalInput.addEventListener("change", async () => {
    const minutes = parseInt(goalInput.value, 10) || 30;
    await api.setDailyGoal(minutes);
    notify(`Meta diaria actualizada a ${minutes} min`, "success");
  });
  container.appendChild(el("div", { class: "row mt-16" }, [el("span", {}, "Minutos por día:"), goalInput]));

  // --- Apariencia ---
  container.appendChild(el("div", { class: "section-heading mt-16" }, "Apariencia"));
  const darkRadio = el("input", { type: "radio", name: "theme", checked: settings.theme !== "light" });
  const lightRadio = el("input", { type: "radio", name: "theme", checked: settings.theme === "light" });
  darkRadio.addEventListener("change", () => darkRadio.checked && setTheme("dark"));
  lightRadio.addEventListener("change", () => lightRadio.checked && setTheme("light"));
  container.appendChild(
    el("div", { class: "row mt-16" }, [
      el("label", { class: "row" }, [darkRadio, "🌙  Oscuro"]),
      el("label", { class: "row" }, [lightRadio, "☀️  Claro"]),
    ])
  );

  async function setTheme(theme) {
    await api.setTheme(theme);
    applyTheme(theme);
    notify(`Tema ${theme === "dark" ? "oscuro" : "claro"} activado`, "success");
  }

  // --- Color de acento ---
  container.appendChild(el("div", { class: "section-heading mt-16" }, "Color de acento"));
  container.appendChild(el("div", { class: "card-subtitle mb-8" }, "Se usa en botones, resaltados y barras de progreso."));
  const accentGrid = el("div", { class: "accent-grid" });
  container.appendChild(accentGrid);

  function paintSwatches(currentAccent) {
    accentGrid.innerHTML = "";
    for (const preset of settings.accent_presets) {
      const swatch = el("button", {
        class: `accent-swatch${preset.color.toLowerCase() === currentAccent.toLowerCase() ? " selected" : ""}`,
        style: `background:${preset.color}; color:${preset.color};`,
        title: preset.name,
        onclick: async () => {
          await api.setAccent(preset.color);
          applyAccent(preset.color);
          notify("Color de acento actualizado", "success");
          paintSwatches(preset.color);
        },
      });
      accentGrid.appendChild(swatch);
    }
    const customInput = el("input", { type: "color", value: currentAccent, style: "width:40px; height:40px; padding:0; border:none; border-radius:50%; cursor:pointer;" });
    customInput.addEventListener("input", async () => {
      await api.setAccent(customInput.value);
      applyAccent(customInput.value);
      notify("Color de acento actualizado", "success");
    });
    accentGrid.appendChild(customInput);
  }
  paintSwatches(settings.accent_color);

  // --- Modo de estudio ---
  container.appendChild(el("div", { class: "section-heading mt-16" }, "Vista de estudio"));
  container.appendChild(
    el("div", { class: "card-subtitle mb-8" }, "Cómo se muestran los cursos al estudiarlos. También se puede cambiar desde dentro del curso.")
  );
  const modeRow = el("div", { class: "row" });
  for (const mode of ["cards", "article", "blocks"]) {
    const radio = el("input", { type: "radio", name: "study-mode", checked: settings.study_view_mode === mode });
    radio.addEventListener("change", async () => {
      if (!radio.checked) return;
      await api.setStudyMode(mode);
      notify(`Vista de estudio: ${STUDY_MODE_LABELS[mode]}`, "success");
    });
    modeRow.appendChild(el("label", { class: "row" }, [radio, STUDY_MODE_LABELS[mode]]));
  }
  container.appendChild(modeRow);

  // --- Almacenamiento ---
  container.appendChild(el("div", { class: "section-heading mt-16" }, "Almacenamiento"));
  container.appendChild(el("div", { class: "card-subtitle" }, "Los datos se guardan localmente en el servidor de esta app (archivos JSON)."));
}
