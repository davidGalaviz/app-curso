import { el, clear } from "../dom.js";

/** Renderiza el árbol de navegación de solo lectura. callbacks: onSelectLesson(id), onSelectQuiz(id). */
export function renderStudySidebar(container, treeNodes, selectedId, callbacks) {
  clear(container);
  container.className = "study-tree";
  for (const node of treeNodes) {
    container.appendChild(renderNode(node, selectedId, callbacks));
  }
}

function renderNode(node, selectedId, callbacks) {
  const wrapper = el("div", {});
  const header = el("div", { class: "study-section-header" }, [
    el("span", { class: "tree-toggle" }, "▾"),
    node.section.title.toUpperCase(),
  ]);
  const childrenWrapper = el("div", { class: "study-children" });
  header.addEventListener("click", () => {
    const collapsed = childrenWrapper.style.display === "none";
    childrenWrapper.style.display = collapsed ? "" : "none";
    header.querySelector(".tree-toggle").textContent = collapsed ? "▾" : "▸";
  });
  wrapper.appendChild(header);

  for (const lesson of node.lessons) {
    childrenWrapper.appendChild(studyItem(lesson.title, selectedId === lesson.id, () => callbacks.onSelectLesson(lesson.id)));
  }
  for (const quiz of node.quizzes) {
    childrenWrapper.appendChild(studyItem(quiz.title, selectedId === quiz.id, () => callbacks.onSelectQuiz(quiz.id)));
  }
  for (const child of node.children) {
    childrenWrapper.appendChild(renderNode(child, selectedId, callbacks));
  }
  wrapper.appendChild(childrenWrapper);
  return wrapper;
}

function studyItem(title, active, onClick) {
  const item = el("div", { class: `study-item${active ? " active" : ""}` }, title);
  item.addEventListener("click", onClick);
  return item;
}
