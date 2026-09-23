import { api } from "../api.js";
import { el, clear } from "../dom.js";
import { openCourseInPlayer, openCourseInCreator, navigate } from "../main.js";
import { renderCourseCard } from "../components/courseCard.js";
import { importFlow } from "../components/exportImport.js";
import { promptDialog } from "../modal.js";
import { notify } from "../toast.js";

export async function renderLibrary(container) {
  const header = el("div", { class: "row" }, [
    el("h2", { class: "top-bar-title stretch" }, "Biblioteca de cursos"),
    el("button", { class: "btn", onclick: () => importFlow(() => renderLibrary(container)) }, "⬆ Importar curso"),
    el(
      "button",
      {
        class: "btn btn-primary",
        onclick: async () => {
          const title = await promptDialog("Título del curso:", { title: "Nuevo curso" });
          if (!title) return;
          const course = await api.createCourse({ title });
          notify(`Curso «${course.title}» creado`, "success");
          openCourseInCreator(course);
        },
      },
      "＋ Nuevo curso"
    ),
  ]);
  container.appendChild(header);

  const filters = el("div", { class: "row mt-16" });
  const searchInput = el("input", { type: "search", placeholder: "Buscar cursos…", style: "max-width:320px;" });
  const statusSelect = el("select", { style: "max-width:200px;" }, [
    el("option", { value: "" }, "Todos los estados"),
    el("option", { value: "not_started" }, "No iniciado"),
    el("option", { value: "in_progress" }, "En progreso"),
    el("option", { value: "completed" }, "Completado"),
  ]);
  const levelSelect = el("select", { style: "max-width:200px;" }, [
    el("option", { value: "" }, "Todos los niveles"),
    el("option", { value: "beginner" }, "Principiante"),
    el("option", { value: "intermediate" }, "Intermedio"),
    el("option", { value: "advanced" }, "Avanzado"),
  ]);
  filters.appendChild(searchInput);
  filters.appendChild(statusSelect);
  filters.appendChild(levelSelect);
  container.appendChild(filters);

  const grid = el("div", { class: "course-grid mt-16" });
  container.appendChild(grid);

  let allCourses = [];

  function applyFilters() {
    const text = searchInput.value.trim().toLowerCase();
    const status = statusSelect.value;
    const level = levelSelect.value;
    const filtered = allCourses.filter((course) => {
      if (text && !course.title.toLowerCase().includes(text)) return false;
      if (status && course.status !== status) return false;
      if (level && course.level !== level) return false;
      return true;
    });
    clear(grid);
    if (!filtered.length) {
      grid.appendChild(el("div", { class: "empty-state" }, "No se encontraron cursos con esos filtros."));
      return;
    }
    for (const course of filtered) {
      grid.appendChild(renderCourseCard(course, { onOpen: openCourseInPlayer }));
    }
  }

  searchInput.addEventListener("input", applyFilters);
  statusSelect.addEventListener("change", applyFilters);
  levelSelect.addEventListener("change", applyFilters);

  allCourses = await api.listCourses();
  applyFilters();
}
