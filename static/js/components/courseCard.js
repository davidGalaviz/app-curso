import { el } from "../dom.js";
import { exportNodeFlow } from "./exportImport.js";

const LEVEL_LABELS = {
  beginner: ["Principiante", "badge-success"],
  intermediate: ["Intermedio", "badge-warning"],
  advanced: ["Avanzado", "badge-danger"],
};

export function renderCourseCard(course, { onOpen } = {}) {
  const [levelLabel, levelClass] = LEVEL_LABELS[course.level] || [course.level, "badge-info"];

  const cover = el("div", { class: "course-cover" }, course.cover_path ? "" : "📘");
  if (course.cover_path) {
    cover.style.backgroundImage = `url('/api/files/stream?path=${encodeURIComponent(course.cover_path)}')`;
    cover.textContent = "";
  }

  const menuBtn = el("button", {
    class: "course-card-menu-btn",
    onclick: (event) => {
      event.stopPropagation();
      exportNodeFlow("course", course.id, course.title);
    },
  }, "⬇");
  menuBtn.title = "Exportar curso";

  const card = el(
    "div",
    { class: "card course-card card-hover", onclick: () => onOpen && onOpen(course) },
    [
      cover,
      menuBtn,
      el("div", { class: "card-title" }, course.title),
      course.description ? el("div", { class: "card-subtitle mt-16" }, course.description) : null,
      el("div", { class: "badges" }, [
        el("span", { class: "badge badge-info" }, course.category || "General"),
        el("span", { class: `badge ${levelClass}` }, levelLabel),
      ]),
      el("div", { class: "progress-bar" }, [
        el("div", { class: "progress-bar-fill", style: `width:${course.progress_percent || 0}%` }),
      ]),
      el("div", { class: "progress-label" }, `${Math.round(course.progress_percent || 0)}% completado`),
    ]
  );
  return card;
}
