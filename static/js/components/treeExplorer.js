import { el, clear } from "../dom.js";
import { api } from "../api.js";
import { promptDialog, confirmDialog } from "../modal.js";
import { notify } from "../toast.js";
import { exportNodeFlow } from "./exportImport.js";

/**
 * Renderiza el árbol jerárquico del curso para el Modo Creador.
 * `callbacks.onSelectLesson(id)` / `onSelectQuiz(id)` / `onChanged()` (tras cualquier edición estructural).
 */
export function renderCourseTree(container, courseId, treeNodes, selectedId, callbacks) {
  clear(container);
  container.className = "tree";
  if (!treeNodes.length) {
    container.appendChild(el("div", { class: "empty-state", style: "padding:10px;" }, "Este curso no tiene secciones todavía. Clic derecho para crear una."));
  }
  for (const node of treeNodes) {
    container.appendChild(renderNode(node, courseId, selectedId, callbacks));
  }
  container.oncontextmenu = (event) => {
    if (event.target !== container) return;
    event.preventDefault();
    showContextMenu(event, [
      { label: "➕ Nueva sección raíz", onClick: () => createSection(courseId, null, callbacks) },
    ]);
  };
}

function renderNode(node, courseId, selectedId, callbacks) {
  const wrapper = el("div", { class: "tree-node" });
  const section = node.section;

  const row = el("div", { class: `tree-row${selectedId === section.id ? " selected" : ""}` }, [
    el("span", {}, "📁"),
    el("span", { class: "stretch" }, section.title),
  ]);
  row.addEventListener("click", () => { callbacks.onSelectSection && callbacks.onSelectSection(section.id); });
  row.addEventListener("contextmenu", (event) => {
    event.preventDefault();
    event.stopPropagation();
    showContextMenu(event, [
      { label: "➕ Nueva subsección", onClick: () => createSection(courseId, section.id, callbacks) },
      { label: "📄 Nueva lección", onClick: () => createLesson(section.id, callbacks) },
      { label: "❓ Nuevo quiz", onClick: () => createQuiz(section.id, callbacks) },
      "-",
      { label: "✏️ Renombrar", onClick: () => renameSection(section, callbacks) },
      { label: "📑 Duplicar", onClick: async () => { await api.duplicateSection(section.id); notify("Duplicado correctamente", "success"); callbacks.onChanged(); } },
      "-",
      { label: "⬇ Exportar esta sección…", onClick: () => exportNodeFlow("section", section.id, section.title) },
      "-",
      { label: "🗑️ Eliminar", onClick: () => deleteNode("section", section.id, callbacks) },
    ]);
  });
  wrapper.appendChild(row);

  const children = el("div", { class: "tree-children" });
  for (const lesson of node.lessons) children.appendChild(renderLessonRow(lesson, selectedId, callbacks));
  for (const quiz of node.quizzes) children.appendChild(renderQuizRow(quiz, selectedId, callbacks));
  for (const child of node.children) children.appendChild(renderNode(child, courseId, selectedId, callbacks));
  wrapper.appendChild(children);

  return wrapper;
}

function renderLessonRow(lesson, selectedId, callbacks) {
  const row = el("div", { class: `tree-row${selectedId === lesson.id ? " selected" : ""}` }, [
    el("span", {}, "📄"),
    el("span", { class: "stretch" }, lesson.title),
  ]);
  row.addEventListener("click", () => callbacks.onSelectLesson(lesson.id));
  row.addEventListener("contextmenu", (event) => {
    event.preventDefault();
    event.stopPropagation();
    showContextMenu(event, [
      { label: "✏️ Renombrar", onClick: () => renameLesson(lesson, callbacks) },
      { label: "📑 Duplicar", onClick: async () => { await api.duplicateLesson(lesson.id); notify("Duplicado correctamente", "success"); callbacks.onChanged(); } },
      "-",
      { label: "⬇ Exportar esta lección…", onClick: () => exportNodeFlow("lesson", lesson.id, lesson.title) },
      "-",
      { label: "🗑️ Eliminar", onClick: () => deleteNode("lesson", lesson.id, callbacks) },
    ]);
  });
  return row;
}

function renderQuizRow(quiz, selectedId, callbacks) {
  const row = el("div", { class: `tree-row${selectedId === quiz.id ? " selected" : ""}` }, [
    el("span", {}, "❓"),
    el("span", { class: "stretch" }, quiz.title),
  ]);
  row.addEventListener("click", () => callbacks.onSelectQuiz(quiz.id));
  row.addEventListener("contextmenu", (event) => {
    event.preventDefault();
    event.stopPropagation();
    showContextMenu(event, [
      { label: "✏️ Renombrar", onClick: () => renameQuiz(quiz, callbacks) },
      { label: "📑 Duplicar", onClick: async () => { await api.duplicateQuiz(quiz.id); notify("Duplicado correctamente", "success"); callbacks.onChanged(); } },
      "-",
      { label: "🗑️ Eliminar", onClick: () => deleteNode("quiz", quiz.id, callbacks) },
    ]);
  });
  return row;
}

async function createSection(courseId, parentId, callbacks) {
  const title = await promptDialog("Nombre de la sección:", { title: "Nueva sección" });
  if (!title) return;
  await api.createSection(courseId, { title, parent_id: parentId });
  notify(`Sección «${title}» creada`, "success");
  callbacks.onChanged();
}

async function createLesson(sectionId, callbacks) {
  const title = await promptDialog("Título de la lección:", { title: "Nueva lección" });
  if (!title) return;
  const lesson = await api.createLesson(sectionId, { title });
  notify(`Lección «${title}» creada`, "success");
  callbacks.onChanged();
  callbacks.onSelectLesson(lesson.id);
}

async function createQuiz(sectionId, callbacks) {
  const title = await promptDialog("Título del quiz:", { title: "Nuevo quiz" });
  if (!title) return;
  const quiz = await api.createQuiz(sectionId, { title });
  notify(`Quiz «${title}» creado`, "success");
  callbacks.onChanged();
  callbacks.onSelectQuiz(quiz.id);
}

async function renameSection(section, callbacks) {
  const title = await promptDialog("Nuevo nombre:", { title: "Renombrar", initialValue: section.title });
  if (!title) return;
  await api.renameSection(section.id, { title });
  notify("Renombrado correctamente", "success");
  callbacks.onChanged();
}

async function renameLesson(lesson, callbacks) {
  const title = await promptDialog("Nuevo nombre:", { title: "Renombrar", initialValue: lesson.title });
  if (!title) return;
  await api.updateLesson(lesson.id, { title });
  notify("Renombrado correctamente", "success");
  callbacks.onChanged();
}

async function renameQuiz(quiz, callbacks) {
  const title = await promptDialog("Nuevo nombre:", { title: "Renombrar", initialValue: quiz.title });
  if (!title) return;
  await api.updateQuiz(quiz.id, { title });
  notify("Renombrado correctamente", "success");
  callbacks.onChanged();
}

async function deleteNode(nodeType, id, callbacks) {
  const confirmed = await confirmDialog("Se moverá a la papelera y podrás restaurarlo después. ¿Continuar?", {
    title: "Mover a la papelera",
    confirmLabel: "Mover a la papelera",
  });
  if (!confirmed) return;
  if (nodeType === "section") await api.deleteSection(id);
  else if (nodeType === "lesson") await api.deleteLesson(id);
  else await api.deleteQuiz(id);
  notify("Movido a la papelera", "info");
  callbacks.onChanged();
}

function showContextMenu(event, items) {
  document.querySelectorAll(".context-menu").forEach((m) => m.remove());
  const menu = el("div", { class: "context-menu", style: `left:${event.clientX}px; top:${event.clientY}px;` });
  for (const item of items) {
    if (item === "-") { menu.appendChild(el("hr")); continue; }
    menu.appendChild(el("button", { onclick: () => { menu.remove(); item.onClick(); } }, item.label));
  }
  document.body.appendChild(menu);
  const close = (e) => { if (!menu.contains(e.target)) { menu.remove(); document.removeEventListener("click", close); } };
  setTimeout(() => document.addEventListener("click", close), 0);
}
