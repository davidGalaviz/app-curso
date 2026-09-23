import { api } from "../api.js";
import { el, clear } from "../dom.js";
import { notify } from "../toast.js";

export async function renderQuizContent(container, courseId, quizId) {
  clear(container);
  container.appendChild(el("div", { class: "empty-state" }, "Cargando quiz…"));
  const quiz = await api.getQuiz(quizId, false);
  clear(container);

  container.appendChild(el("h2", { class: "top-bar-title" }, quiz.title));

  const questionsWrapper = el("div", {});
  container.appendChild(questionsWrapper);

  const answerGetters = [];
  const sortedQuestions = [...quiz.questions].sort((a, b) => a.order - b.order);
  sortedQuestions.forEach((question, index) => {
    const { node, getAnswer } = renderQuestion(question, index + 1);
    questionsWrapper.appendChild(node);
    answerGetters.push({ id: question.question_id, getAnswer });
  });

  const resultLabel = el("div", { class: "card-subtitle mt-16" });
  const submitBtn = el(
    "button",
    {
      class: "btn btn-primary mt-16",
      onclick: async () => {
        const answers = {};
        for (const { id, getAnswer } of answerGetters) answers[id] = getAnswer();
        const result = await api.submitQuizAttempt(quizId, courseId, answers);
        const status = result.passed ? "✅ Aprobado" : "❌ No aprobado";
        resultLabel.textContent = `${status} · Puntaje: ${result.score_percent}% (${result.correct_count}/${result.total_count} correctas)`;
        notify(`Quiz enviado · ${result.score_percent}%`, result.passed ? "success" : "warning");
      },
    },
    "Enviar respuestas"
  );
  container.appendChild(submitBtn);
  container.appendChild(resultLabel);
}

function renderQuestion(question, index) {
  const card = el("div", { class: "card", style: "padding:18px; margin-bottom:14px;" });
  card.appendChild(el("div", { class: "card-title mb-8" }, `${index}. ${question.prompt}`));

  const body = el("div", {});
  card.appendChild(body);
  let getAnswer = () => null;

  if (question.type === "single_choice" || question.type === "true_false") {
    const name = `q-${question.question_id}`;
    const radios = question.options.map((opt) =>
      el("label", { class: "row mb-8" }, [el("input", { type: "radio", name, value: opt }), opt])
    );
    radios.forEach((label) => body.appendChild(label));
    getAnswer = () => {
      const checked = body.querySelector(`input[name="${name}"]:checked`);
      return checked ? [checked.value] : [];
    };
  } else if (question.type === "multiple_choice") {
    const checkboxes = question.options.map((opt) => {
      const input = el("input", { type: "checkbox", value: opt });
      body.appendChild(el("label", { class: "row mb-8" }, [input, opt]));
      return input;
    });
    getAnswer = () => checkboxes.filter((c) => c.checked).map((c) => c.value);
  } else if (question.type === "ordering") {
    const list = el("div", { class: "file-browser-list" });
    let order = [...question.options];
    function renderList() {
      clear(list);
      order.forEach((item, i) => {
        const row = el("div", { class: "file-browser-item" }, [
          el("span", { class: "stretch" }, item),
          el("button", { class: "btn-icon", disabled: i === 0, onclick: () => { [order[i - 1], order[i]] = [order[i], order[i - 1]]; renderList(); } }, "↑"),
          el("button", { class: "btn-icon", disabled: i === order.length - 1, onclick: () => { [order[i + 1], order[i]] = [order[i], order[i + 1]]; renderList(); } }, "↓"),
        ]);
        list.appendChild(row);
      });
    }
    renderList();
    body.appendChild(list);
    getAnswer = () => order;
  } else if (question.type === "matching") {
    const inputs = question.options.map((pair) => {
      const input = el("input", { type: "text", placeholder: "Escribe la coincidencia…" });
      body.appendChild(el("div", { class: "mb-8" }, [el("label", { class: "field-label" }, `${pair.left}  →`), input]));
      return { left: pair.left, input };
    });
    getAnswer = () => inputs.map(({ left, input }) => ({ left, right: input.value }));
  } else if (question.type === "short_answer") {
    const input = el("input", { type: "text", placeholder: "Tu respuesta…" });
    body.appendChild(input);
    getAnswer = () => input.value;
  }

  return { node: card, getAnswer };
}
