import { el, clear } from "../dom.js";

export const QUESTION_TYPE_LABELS = {
  single_choice: "Opción múltiple (una respuesta)",
  multiple_choice: "Varias respuestas",
  true_false: "Verdadero/Falso",
  matching: "Relacionar columnas",
  ordering: "Ordenar pasos",
  short_answer: "Respuesta corta",
};

/** Crea el editor de UNA pregunta. `question` se muta directamente. `onDelete(question)`. */
export function renderQuestionEditor(question, onDelete) {
  const card = el("div", { class: "card", style: "padding:16px; margin-bottom:14px;" });

  const typeSelect = el(
    "select",
    { style: "max-width:280px;" },
    Object.entries(QUESTION_TYPE_LABELS).map(([value, label]) =>
      el("option", { value, selected: value === question.type ? "selected" : null }, label)
    )
  );

  const topRow = el("div", { class: "row mb-8" }, [
    typeSelect,
    el("div", { class: "stretch" }),
    el("button", { class: "btn-icon", onclick: () => onDelete(question) }, "🗑️"),
  ]);
  card.appendChild(topRow);

  const promptInput = el("textarea", { placeholder: "Escribe el enunciado de la pregunta…", style: "min-height:56px;" });
  promptInput.value = question.prompt || "";
  promptInput.addEventListener("input", () => { question.prompt = promptInput.value; });
  card.appendChild(promptInput);

  const optionsContainer = el("div", { class: "mt-16" });
  card.appendChild(optionsContainer);

  const addOptionBtn = el("button", { class: "btn mt-16" }, "＋ Agregar opción");
  card.appendChild(addOptionBtn);

  const explanationInput = el("input", { type: "text", placeholder: "Explicación / retroalimentación (opcional)" });
  explanationInput.value = question.explanation || "";
  explanationInput.addEventListener("input", () => { question.explanation = explanationInput.value; });
  card.appendChild(el("div", { class: "mt-16" }, [explanationInput]));

  const pointsRow = el("div", { class: "row mt-16" });
  pointsRow.appendChild(el("label", { class: "field-label" }, "Puntos:"));
  const pointsInput = el("input", { type: "number", value: question.points || 1, min: 0.5, step: 0.5, style: "width:100px;" });
  pointsInput.addEventListener("input", () => { question.points = parseFloat(pointsInput.value) || 1; });
  pointsRow.appendChild(pointsInput);
  card.appendChild(pointsRow);

  function rebuildOptions() {
    clear(optionsContainer);
    const type = question.type;

    if (type === "true_false") {
      addOptionBtn.style.display = "none";
      question.options = ["Verdadero", "Falso"];
      for (const value of question.options) {
        addChoiceRow(value, question.correct.includes(value), false, (checked) => setCorrectSingle(value, checked));
      }
    } else if (type === "short_answer") {
      addOptionBtn.style.display = "";
      addOptionBtn.textContent = "＋ Agregar respuesta aceptada";
      if (!question.correct.length) question.correct = [""];
      question.correct.forEach((value, index) => addShortAnswerRow(value, index));
    } else if (type === "matching") {
      addOptionBtn.style.display = "";
      addOptionBtn.textContent = "＋ Agregar par";
      if (!question.options.length) question.options = [{ left: "", right: "" }];
      question.correct = question.options;
      question.options.forEach((pair, index) => addMatchingRow(pair, index));
    } else {
      addOptionBtn.style.display = "";
      addOptionBtn.textContent = "＋ Agregar opción";
      if (!question.options.length) question.options = ["", ""];
      question.options.forEach((value, index) =>
        addChoiceRow(value, question.correct.includes(value), true, (checked) => toggleCorrect(value, checked), index)
      );
    }
  }

  function setCorrectSingle(value, checked) {
    question.correct = checked ? [value] : [];
    rebuildOptions();
  }

  function toggleCorrect(value, checked) {
    const set = new Set(question.correct);
    if (checked) set.add(value); else set.delete(value);
    question.correct = [...set];
  }

  function addChoiceRow(value, checked, deletable, onCheck, index) {
    const isSingle = question.type === "single_choice" || question.type === "true_false";
    const checkbox = el("input", { type: isSingle ? "radio" : "checkbox", name: isSingle ? `q-${question.question_id}` : null });
    checkbox.checked = checked;
    checkbox.addEventListener("change", () => onCheck(checkbox.checked));

    const textInput = el("input", { type: "text", value, placeholder: "Texto de la opción", disabled: question.type === "true_false" });
    textInput.addEventListener("input", () => {
      const oldValue = question.options[index];
      question.options[index] = textInput.value;
      const correctIndex = question.correct.indexOf(oldValue);
      if (correctIndex !== -1) question.correct[correctIndex] = textInput.value;
    });

    const row = el("div", { class: "row mb-8" }, [checkbox, textInput]);
    if (deletable) {
      row.appendChild(
        el("button", {
          class: "btn-icon",
          onclick: () => {
            question.options.splice(index, 1);
            question.correct = question.correct.filter((v) => v !== value);
            rebuildOptions();
          },
        }, "✕")
      );
    }
    optionsContainer.appendChild(row);
  }

  function addShortAnswerRow(value, index) {
    const input = el("input", { type: "text", value, placeholder: "Respuesta aceptada" });
    input.addEventListener("input", () => { question.correct[index] = input.value; });
    const row = el("div", { class: "row mb-8" }, [
      input,
      el("button", { class: "btn-icon", onclick: () => { question.correct.splice(index, 1); rebuildOptions(); } }, "✕"),
    ]);
    optionsContainer.appendChild(row);
  }

  function addMatchingRow(pair, index) {
    const leftInput = el("input", { type: "text", value: pair.left || "", placeholder: "Columna izquierda" });
    leftInput.addEventListener("input", () => { pair.left = leftInput.value; });
    const rightInput = el("input", { type: "text", value: pair.right || "", placeholder: "Coincide con…" });
    rightInput.addEventListener("input", () => { pair.right = rightInput.value; });
    const row = el("div", { class: "row mb-8" }, [
      leftInput,
      el("span", {}, "↔"),
      rightInput,
      el("button", {
        class: "btn-icon",
        onclick: () => { question.options.splice(index, 1); question.correct = question.options; rebuildOptions(); },
      }, "✕"),
    ]);
    optionsContainer.appendChild(row);
  }

  addOptionBtn.addEventListener("click", () => {
    if (question.type === "matching") question.options.push({ left: "", right: "" });
    else if (question.type === "short_answer") question.correct.push("");
    else question.options.push("");
    rebuildOptions();
  });

  typeSelect.addEventListener("change", () => {
    question.type = typeSelect.value;
    question.options = [];
    question.correct = [];
    rebuildOptions();
  });

  rebuildOptions();
  return card;
}
