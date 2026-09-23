import { api } from "../api.js";
import { el, clear } from "../dom.js";
import { appState } from "../main.js";
import { notify } from "../toast.js";
import { renderCourseTree } from "../components/treeExplorer.js";
import { renderBlockEditor, BLOCK_TYPES } from "../components/blockEditor.js";
import { renderQuestionEditor } from "../components/questionEditor.js";
import { browseServerFiles } from "../fileBrowser.js";
import { exportNodeFlow } from "../components/exportImport.js";

const BLOCK_LABELS = {
  text: "Texto enriquecido", video: "Video", pdf: "PDF", image: "Imagen", file: "Archivo adjunto",
  code: "Código", link: "Enlace", note: "Nota", list: "Lista",
};
const BLOCK_ICONS = {
  text: "📝", video: "🎬", pdf: "📕", image: "🖼️", file: "📎",
  code: "💻", link: "🔗", note: "🗒️", list: "📋",
};

export async function renderCreator(container) {
  const course = appState.currentCourse;
  if (!course) {
    container.appendChild(el("div", { class: "empty-state", style: "padding:24px;" }, "Elige un curso desde la Biblioteca para editarlo."));
    return;
  }

  const layout = el("div", { class: "split-layout" });
  const left = el("div", { class: "split-left" });
  const right = el("div", { class: "split-right" });
  layout.appendChild(left);
  layout.appendChild(right);
  container.appendChild(layout);

  const titleLabel = el("div", { class: "section-heading" }, course.title);
  left.appendChild(titleLabel);

  const infoBtn = el("button", { class: "btn", onclick: () => showCourseInfo(course, right, titleLabel) }, "⚙️ Información del curso");
  left.appendChild(infoBtn);

  const exportBtn = el("button", { class: "btn", onclick: () => exportNodeFlow("course", course.id, course.title) }, "⬇  Exportar este curso");
  left.appendChild(exportBtn);

  const treeContainer = el("div", { class: "stretch" });
  left.appendChild(treeContainer);

  let selectedId = null;

  async function refreshTree() {
    const tree = await api.getTree(course.id);
    renderCourseTree(treeContainer, course.id, tree, selectedId, {
      onSelectSection: () => {},
      onSelectLesson: (id) => { selectedId = id; showLessonEditor(id, right, refreshTree); refreshTree(); },
      onSelectQuiz: (id) => { selectedId = id; showQuizEditor(id, right); refreshTree(); },
      onChanged: refreshTree,
    });
  }

  await refreshTree();
  showCourseInfo(course, right, titleLabel);
}

// --- Panel de información del curso ---

function showCourseInfo(course, right, titleLabel) {
  clear(right);
  const titleInput = el("input", { type: "text", value: course.title });
  const descInput = el("textarea", { style: "min-height:80px;" });
  descInput.value = course.description || "";
  const categoryInput = el("input", { type: "text", value: course.category || "General" });
  const levelSelect = el("select", {}, [
    el("option", { value: "beginner", selected: course.level === "beginner" ? "selected" : null }, "Principiante"),
    el("option", { value: "intermediate", selected: course.level === "intermediate" ? "selected" : null }, "Intermedio"),
    el("option", { value: "advanced", selected: course.level === "advanced" ? "selected" : null }, "Avanzado"),
  ]);
  const coverInput = el("input", { type: "text", readonly: true, value: course.cover_path || "", placeholder: "Ninguna portada seleccionada" });
  const coverBtn = el("button", { class: "btn" }, "Seleccionar portada…");
  coverBtn.addEventListener("click", async () => {
    const picked = await browseServerFiles({ mode: "file", mediaOnly: true, title: "Elegir imagen de portada" });
    if (picked) { coverInput.value = picked.path; }
  });

  right.appendChild(
    el("div", { style: "max-width:640px;" }, [
      el("label", { class: "field-label" }, "Título del curso"),
      el("div", { class: "mb-8" }, [titleInput]),
      el("label", { class: "field-label" }, "Descripción"),
      el("div", { class: "mb-8" }, [descInput]),
      el("div", { class: "row" }, [
        el("div", { class: "stretch" }, [el("label", { class: "field-label" }, "Categoría"), categoryInput]),
        el("div", { class: "stretch" }, [el("label", { class: "field-label" }, "Nivel"), levelSelect]),
      ]),
      el("label", { class: "field-label mt-16" }, "Portada"),
      el("div", { class: "row mb-8" }, [coverInput, coverBtn]),
      el(
        "button",
        {
          class: "btn btn-primary mt-16",
          onclick: async () => {
            const updated = await api.updateCourse(course.id, {
              title: titleInput.value.trim() || course.title,
              description: descInput.value,
              category: categoryInput.value.trim() || "General",
              level: levelSelect.value,
              cover_path: coverInput.value || null,
            });
            Object.assign(course, updated);
            titleLabel.textContent = course.title;
            notify("Información del curso guardada", "success");
          },
        },
        "Guardar información del curso"
      ),
    ])
  );
}

// --- Editor de lecciones ---

async function showLessonEditor(lessonId, right, onSaved) {
  clear(right);
  right.appendChild(el("div", { class: "empty-state" }, "Cargando lección…"));
  const lesson = await api.getLesson(lessonId);
  clear(right);

  const titleInput = el("input", { type: "text", value: lesson.title });
  const saveBtn = el("button", { class: "btn btn-primary", onclick: saveLesson }, "Guardar lección");

  right.appendChild(el("div", { class: "row mb-8" }, [titleInput, saveBtn]));

  const descInput = el("textarea", { style: "min-height:56px;" });
  descInput.value = lesson.description || "";
  right.appendChild(el("div", { class: "mb-8" }, [descInput]));

  const addBlockWrapper = el("div", { style: "position:relative;" });
  const addBlockBtn = el("button", { class: "btn btn-primary mb-8" }, "＋ Agregar bloque");
  const addBlockMenu = el("div", { class: "context-menu", style: "display:none; position:absolute; left:0; top:38px;" });
  for (const type of BLOCK_TYPES) {
    addBlockMenu.appendChild(
      el("button", {
        onclick: () => {
          addBlockMenu.style.display = "none";
          const block = { block_id: crypto.randomUUID(), type, data: {}, order: lesson.blocks.length };
          lesson.blocks.push(block);
          blockList.appendChild(renderBlockEditor(block, blockCallbacks));
        },
      }, `${BLOCK_ICONS[type]}  ${BLOCK_LABELS[type]}`)
    );
  }
  addBlockBtn.addEventListener("click", () => { addBlockMenu.style.display = addBlockMenu.style.display === "none" ? "block" : "none"; });
  document.addEventListener("click", (event) => { if (!addBlockWrapper.contains(event.target)) addBlockMenu.style.display = "none"; });
  addBlockWrapper.appendChild(addBlockBtn);
  addBlockWrapper.appendChild(addBlockMenu);
  right.appendChild(addBlockWrapper);

  const blockList = el("div", { class: "mt-16" });
  right.appendChild(blockList);

  const blockCallbacks = {
    onMoveUp(block) { moveBlock(block, -1); },
    onMoveDown(block) { moveBlock(block, 1); },
    onDuplicate(block) {
      const copy = JSON.parse(JSON.stringify(block));
      copy.block_id = crypto.randomUUID();
      const index = lesson.blocks.indexOf(block);
      lesson.blocks.splice(index + 1, 0, copy);
      rebuildBlockList();
    },
    onDelete(block) {
      lesson.blocks = lesson.blocks.filter((b) => b !== block);
      rebuildBlockList();
    },
  };

  function moveBlock(block, delta) {
    const index = lesson.blocks.indexOf(block);
    const newIndex = index + delta;
    if (newIndex < 0 || newIndex >= lesson.blocks.length) return;
    lesson.blocks.splice(index, 1);
    lesson.blocks.splice(newIndex, 0, block);
    rebuildBlockList();
  }

  function rebuildBlockList() {
    clear(blockList);
    lesson.blocks.forEach((block, index) => {
      block.order = index;
      blockList.appendChild(renderBlockEditor(block, blockCallbacks));
    });
  }

  async function saveLesson() {
    lesson.title = titleInput.value.trim() || lesson.title;
    lesson.description = descInput.value;
    lesson.blocks.forEach((b, i) => { b.order = i; });
    await api.updateLesson(lessonId, { title: lesson.title, description: lesson.description, blocks: lesson.blocks });
    notify(`Lección «${lesson.title}» guardada`, "success");
    if (onSaved) onSaved();
  }

  rebuildBlockList();
}

// --- Editor de quizzes ---

async function showQuizEditor(quizId, right) {
  clear(right);
  right.appendChild(el("div", { class: "empty-state" }, "Cargando quiz…"));
  const quiz = await api.getQuiz(quizId, true);
  clear(right);

  const titleInput = el("input", { type: "text", value: quiz.title });
  const saveBtn = el("button", { class: "btn btn-primary", onclick: saveQuiz }, "Guardar quiz");
  right.appendChild(el("div", { class: "row mb-8" }, [titleInput, saveBtn]));

  const minScoreInput = el("input", { type: "number", value: quiz.settings.min_score_percent, min: 0, max: 100, style: "width:90px;" });
  const maxAttemptsInput = el("input", { type: "number", value: quiz.settings.max_attempts, min: 0, style: "width:90px;" });
  const shuffleQCheck = el("input", { type: "checkbox" });
  shuffleQCheck.checked = quiz.settings.shuffle_questions;
  const shuffleACheck = el("input", { type: "checkbox" });
  shuffleACheck.checked = quiz.settings.shuffle_answers;

  right.appendChild(
    el("div", { class: "row mb-8", style: "flex-wrap:wrap;" }, [
      el("span", {}, "Puntaje mínimo (%):"), minScoreInput,
      el("span", {}, "Intentos máximos (0=ilimitado):"), maxAttemptsInput,
      el("label", { class: "row" }, [shuffleQCheck, "Mezclar preguntas"]),
      el("label", { class: "row" }, [shuffleACheck, "Mezclar respuestas"]),
    ])
  );

  const addQuestionBtn = el("button", { class: "btn btn-primary mb-8" }, "＋ Agregar pregunta");
  right.appendChild(addQuestionBtn);

  const questionsList = el("div");
  right.appendChild(questionsList);

  function rebuildQuestions() {
    clear(questionsList);
    for (const question of quiz.questions) {
      questionsList.appendChild(renderQuestionEditor(question, (q) => {
        quiz.questions = quiz.questions.filter((x) => x !== q);
        rebuildQuestions();
      }));
    }
  }

  addQuestionBtn.addEventListener("click", () => {
    quiz.questions.push({
      question_id: crypto.randomUUID(), type: "single_choice", prompt: "",
      options: [], correct: [], explanation: "", points: 1, order: quiz.questions.length,
    });
    rebuildQuestions();
  });

  async function saveQuiz() {
    quiz.title = titleInput.value.trim() || quiz.title;
    quiz.questions.forEach((q, i) => { q.order = i; });
    const settings = {
      min_score_percent: parseFloat(minScoreInput.value) || 0,
      max_attempts: parseInt(maxAttemptsInput.value, 10) || 0,
      shuffle_questions: shuffleQCheck.checked,
      shuffle_answers: shuffleACheck.checked,
      show_explanations: true,
    };
    await api.updateQuiz(quizId, { title: quiz.title, questions: quiz.questions, settings });
    notify(`Quiz «${quiz.title}» guardado`, "success");
  }

  rebuildQuestions();
}
