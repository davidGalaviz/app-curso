import { api } from "../api.js";
import { el, clear } from "../dom.js";
import { appState } from "../main.js";
import { renderStudySidebar } from "../components/studySidebar.js";
import { renderLessonContent } from "../components/lessonContent.js";
import { renderQuizContent } from "../components/quizContent.js";

const MODE_LABELS = { cards: "🗂️  Tarjetas", article: "📄  Artículo", blocks: "🧱  Bloques" };

export async function renderPlayer(container) {
  const course = appState.currentCourse;
  if (!course) {
    container.appendChild(el("div", { class: "empty-state", style: "padding:24px;" }, "Elige un curso desde la Biblioteca para estudiarlo."));
    return;
  }

  const outer = el("div", { style: "display:flex; flex-direction:column; height:100%;" });
  const switcherRow = el("div", { class: "segmented", style: "padding:10px 16px 0 16px; justify-content:flex-end;" });
  const modeArea = el("div", { class: "stretch", style: "overflow:hidden; min-height:0;" });
  outer.appendChild(switcherRow);
  outer.appendChild(modeArea);
  container.appendChild(outer);

  const settings = await api.getSettings();
  let currentMode = settings.study_view_mode || "blocks";

  const buttons = {};
  for (const mode of ["cards", "article", "blocks"]) {
    const btn = el("button", { class: "segmented-btn", onclick: () => switchMode(mode) }, MODE_LABELS[mode]);
    buttons[mode] = btn;
    switcherRow.appendChild(btn);
  }

  function updateButtons() {
    Object.entries(buttons).forEach(([mode, btn]) => btn.classList.toggle("active", mode === currentMode));
  }

  async function switchMode(mode) {
    currentMode = mode;
    updateButtons();
    await api.setStudyMode(mode);
    renderMode(mode);
  }

  function renderMode(mode) {
    clear(modeArea);
    modeArea.style.display = "flex";
    if (mode === "cards") renderCardsMode(modeArea, course);
    else renderSidebarMode(modeArea, course, mode === "article");
  }

  updateButtons();
  renderMode(currentMode);
}

// --- Modos Bloques / Artículo (comparten la misma navegación por árbol) ---

async function renderSidebarMode(container, course, articleStyle) {
  const layout = el("div", { class: "split-layout" });
  const left = el("div", { class: "split-left" });
  const right = el("div", { class: "split-right" });
  if (articleStyle) right.style.maxWidth = "760px";
  layout.appendChild(left);
  layout.appendChild(right);
  container.appendChild(layout);

  left.appendChild(el("div", { class: "section-heading" }, course.title));
  const treeContainer = el("div", { class: "stretch" });
  left.appendChild(treeContainer);

  let selectedId = null;
  let activeContent = null;

  const tree = await api.getTree(course.id);

  const callbacks = {
    onSelectLesson: async (lessonId) => {
      if (activeContent) activeContent.destroy();
      selectedId = lessonId;
      renderStudySidebar(treeContainer, tree, selectedId, callbacks);
      const lesson = await api.getLesson(lessonId);
      activeContent = renderLessonContent(right, course.id, lesson, articleStyle);
      api.recalcProgress(course.id);
    },
    onSelectQuiz: async (quizId) => {
      if (activeContent) { activeContent.destroy?.(); activeContent = null; }
      selectedId = quizId;
      renderStudySidebar(treeContainer, tree, selectedId, callbacks);
      await renderQuizContent(right, course.id, quizId);
      api.recalcProgress(course.id);
    },
  };
  renderStudySidebar(treeContainer, tree, selectedId, callbacks);
}

// --- Modo Tarjetas ---

function countItems(node) {
  let total = node.lessons.length + node.quizzes.length;
  for (const child of node.children) total += countItems(child);
  return total;
}

async function renderCardsMode(container, course) {
  const wrapper = el("div", { style: "display:flex; flex-direction:column; height:100%;" });
  const header = el("div", { class: "row", style: "padding:16px 24px 8px 24px;" });
  const backBtn = el("button", { class: "btn", style: "display:none;" }, "← Volver");
  const breadcrumb = el("div", { class: "section-heading" }, course.title);
  header.appendChild(backBtn);
  header.appendChild(breadcrumb);
  wrapper.appendChild(header);

  const contentArea = el("div", { class: "stretch", style: "overflow-y:auto; padding: 0 24px 24px 24px;" });
  wrapper.appendChild(contentArea);
  container.appendChild(wrapper);

  // Historial simple: cada entrada sabe cómo volver a dibujarse.
  const history = [];

  function pushHistory(renderFn) {
    history.push(renderFn);
  }

  function showTopicList(nodes, breadcrumbText, { asHistoryEntry = true } = {}) {
    if (asHistoryEntry) pushHistory(() => showTopicList(nodes, breadcrumbText, { asHistoryEntry: false }));
    breadcrumb.textContent = breadcrumbText;
    backBtn.style.display = history.length > 1 ? "" : "none";
    clear(contentArea);

    if (!nodes.length) {
      contentArea.appendChild(el("div", { class: "empty-state" }, "Este curso todavía no tiene contenido."));
      return;
    }
    for (const node of nodes) {
      const count = countItems(node);
      const row = el("div", { class: "card topic-row card-hover" }, [
        el("span", { class: "topic-icon" }, "📁"),
        el("div", { class: "topic-info" }, [
          el("div", { class: "card-title" }, node.section.title),
          el("div", { class: "card-subtitle" }, `${count} clase${count !== 1 ? "s" : ""}`),
        ]),
        el("button", { class: "btn" }, "Abrir tema"),
      ]);
      row.addEventListener("click", () => openNode(node));
      contentArea.appendChild(row);
    }
  }

  function openNode(node) {
    if (node.children.length) {
      showTopicList(node.children, node.section.title);
    } else {
      showLessonGrid(node);
    }
  }

  function showLessonGrid(node, asHistoryEntry = true) {
    if (asHistoryEntry) pushHistory(() => showLessonGrid(node, false));
    breadcrumb.textContent = node.section.title;
    backBtn.style.display = "";
    clear(contentArea);

    contentArea.appendChild(el("div", { class: "section-heading" }, `Clases de «${node.section.title}»`));
    const grid = el("div", { class: "lesson-card-grid mt-16" });
    contentArea.appendChild(grid);

    node.lessons.forEach((lesson, index) => {
      const card = buildLessonCard(`Clase ${index + 1}`, lesson.title, false, () => openLessonDetail(lesson.id));
      grid.appendChild(card);
      api.getLessonProgress(lesson.id, course.id).then((p) => updateCardBadge(card, p.completed));
    });
    node.quizzes.forEach((quiz) => {
      const card = buildLessonCard("Quiz", quiz.title, false, () => openQuizDetail(quiz.id));
      grid.appendChild(card);
    });
  }

  function buildLessonCard(indexLabel, title, completed, onClick) {
    const card = el("div", { class: "card lesson-card card-hover" }, [
      el("div", { class: "lesson-card-top" }, [
        el("span", { class: "card-subtitle" }, indexLabel),
        el("span", { class: `badge ${completed ? "badge-success" : "badge-warning"}` }, completed ? "Completado" : "Pendiente"),
      ]),
      el("div", { class: "card-title" }, title),
    ]);
    card.addEventListener("click", onClick);
    return card;
  }

  function updateCardBadge(card, completed) {
    const badge = card.querySelector(".badge");
    if (!badge) return;
    badge.className = `badge ${completed ? "badge-success" : "badge-warning"}`;
    badge.textContent = completed ? "Completado" : "Pendiente";
  }

  async function openLessonDetail(lessonId, asHistoryEntry = true) {
    if (asHistoryEntry) pushHistory(() => openLessonDetail(lessonId, false));
    backBtn.style.display = "";
    clear(contentArea);
    const lesson = await api.getLesson(lessonId);
    breadcrumb.textContent = lesson.title;
    renderLessonContent(contentArea, course.id, lesson, false);
    api.recalcProgress(course.id);
  }

  async function openQuizDetail(quizId, asHistoryEntry = true) {
    if (asHistoryEntry) pushHistory(() => openQuizDetail(quizId, false));
    backBtn.style.display = "";
    clear(contentArea);
    await renderQuizContent(contentArea, course.id, quizId);
    api.recalcProgress(course.id);
  }

  backBtn.addEventListener("click", () => {
    history.pop(); // quita la página actual
    const previous = history.pop(); // toma la anterior (se re-agregará sola al ejecutarse)
    if (previous) previous();
  });

  const roots = await api.getTree(course.id);
  showTopicList(roots, course.title);
}
