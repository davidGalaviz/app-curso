import { api } from "../api.js";
import { el, clear, formatSeconds } from "../dom.js";
import { notify } from "../toast.js";

/**
 * Renderiza el contenido de una lección (bloques) dentro de `container`.
 * `articleStyle`: true para el modo Artículo (sin tarjetas alrededor de cada bloque).
 * Devuelve un objeto con `destroy()` para detener temporizadores y guardar tiempo estudiado al salir.
 */
export function renderLessonContent(container, courseId, lesson, articleStyle = false) {
  clear(container);
  const sessionStart = performance.now();
  let completed = false;

  const header = el("div", { class: "lesson-header" }, [
    el("h2", {}, lesson.title),
  ]);
  const completeBtn = articleStyle
    ? el("button", { class: "btn-icon", title: "Marcar/desmarcar como completada" }, "✓")
    : el("button", { class: "btn btn-primary" }, "Marcar como completada ✓");
  header.appendChild(completeBtn);
  container.appendChild(header);

  function applyCompleteStyle() {
    if (articleStyle) {
      completeBtn.textContent = completed ? "✓ ✔" : "✓";
      completeBtn.className = completed ? "btn btn-primary" : "btn-icon";
    } else {
      completeBtn.textContent = completed ? "✓ Completada (clic para desmarcar)" : "Marcar como completada ✓";
      completeBtn.className = completed ? "btn" : "btn btn-primary";
    }
  }

  completeBtn.addEventListener("click", async () => {
    completed = !completed;
    await api.markLessonCompleted(lesson.id, courseId, completed);
    applyCompleteStyle();
    notify(completed ? "Lección marcada como completada" : "Se quitó la marca de completada", completed ? "success" : "info");
  });

  api.getLessonProgress(lesson.id, courseId).then((progress) => {
    completed = progress.completed;
    applyCompleteStyle();
  });

  if (lesson.description) {
    container.appendChild(el("div", { class: "card-subtitle mb-8" }, lesson.description));
  }

  const body = el("div", {});
  container.appendChild(body);

  const sortedBlocks = [...lesson.blocks].sort((a, b) => a.order - b.order);
  for (const block of sortedBlocks) {
    body.appendChild(renderBlock(block, courseId, lesson, articleStyle));
  }

  function flushTimeSpent() {
    const elapsed = (performance.now() - sessionStart) / 1000;
    if (elapsed > 1) api.addTimeSpent(courseId, lesson.id, "lesson", elapsed).catch(() => {});
  }

  return { destroy: flushTimeSpent };
}

function blockCard(articleStyle) {
  return el("div", { class: `block-card${articleStyle ? " article-style" : ""}` });
}

function missingFileNote(path) {
  return el("div", { class: "badge badge-danger", style: "display:block; white-space:normal;" }, `⚠️ Archivo no encontrado en la ruta original: ${path}`);
}

function renderBlock(block, courseId, lesson, articleStyle) {
  const card = blockCard(articleStyle);
  const data = block.data || {};

  if (block.type === "text") {
    const viewer = el("div", { html: data.html || "", style: `height:${data.height || 200}px; overflow-y:auto;` });
    if (articleStyle) viewer.style.fontSize = "14px";
    card.appendChild(viewer);
  } else if (block.type === "video") {
    if (!data.path) { card.appendChild(missingFileNote(data.path || "(sin ruta)")); return card; }
    card.appendChild(renderVideoBlock(data.path, courseId, lesson));
  } else if (block.type === "pdf") {
    if (!data.path) { card.appendChild(missingFileNote(data.path || "(sin ruta)")); return card; }
    const filename = data.filename || data.path.split(/[\\/]/).pop();
    card.appendChild(
      el("div", { class: "row mb-8" }, [
        el("span", { style: "font-size:20px;" }, "📄"),
        el("span", { class: "card-title stretch" }, filename),
        el("a", { class: "btn", href: api.downloadUrl(data.path, filename), download: filename }, "⬇  Descargar"),
      ])
    );
    card.appendChild(el("iframe", { class: "lesson-pdf", src: api.streamUrl(data.path) }));
  } else if (block.type === "image") {
    if (!data.path) { card.appendChild(missingFileNote(data.path || "(sin ruta)")); return card; }
    card.appendChild(el("img", { class: "lesson-image", src: api.streamUrl(data.path) }));
  } else if (block.type === "file") {
    const filename = data.filename || (data.path || "").split(/[\\/]/).pop();
    card.appendChild(
      el("div", { class: "row" }, [
        el("span", {}, `📎 ${filename}`),
        el("a", { class: "btn stretch", style: "max-width:160px;", href: api.downloadUrl(data.path, filename), download: filename }, "Abrir/Descargar"),
      ])
    );
  } else if (block.type === "code") {
    card.appendChild(el("pre", { class: "code-editor", style: "margin:0; white-space:pre-wrap;" }, data.code || ""));
  } else if (block.type === "link") {
    const label = data.label || data.url;
    card.appendChild(el("div", { html: `🔗 <a href="${data.url}" target="_blank" rel="noopener">${label}</a>` }));
  } else if (block.type === "note") {
    card.appendChild(el("div", { class: "note-block" }, data.text || ""));
  } else if (block.type === "list") {
    const tag = data.ordered ? "ol" : "ul";
    const itemsHtml = (data.items || []).map((item) => `<li>${item}</li>`).join("");
    card.appendChild(el("div", { html: `<${tag}>${itemsHtml}</${tag}>` }));
  }

  return card;
}

function renderVideoBlock(path, courseId, lesson) {
  const wrapper = el("div", {});
  const video = el("video", { class: "lesson-video", controls: "controls", src: api.streamUrl(path) });
  wrapper.appendChild(video);

  api.getLessonProgress(lesson.id, courseId).then((progress) => {
    if (progress.video_position_seconds > 1) {
      video.currentTime = progress.video_position_seconds;
    }
  });

  let saveTimer = null;
  video.addEventListener("timeupdate", () => {
    if (saveTimer) return;
    saveTimer = setTimeout(() => {
      saveTimer = null;
      api.saveVideoPosition(lesson.id, courseId, video.currentTime).catch(() => {});
    }, 3000);
  });

  // Atajos de teclado básicos cuando el video está enfocado.
  video.tabIndex = 0;
  video.addEventListener("keydown", (event) => {
    if (event.key === " ") { event.preventDefault(); video.paused ? video.play() : video.pause(); }
    else if (event.key === "ArrowLeft") video.currentTime = Math.max(0, video.currentTime - 10);
    else if (event.key === "ArrowRight") video.currentTime = Math.min(video.duration || Infinity, video.currentTime + 10);
    else if (event.key === "ArrowUp") { event.preventDefault(); video.volume = Math.min(1, video.volume + 0.1); }
    else if (event.key === "ArrowDown") { event.preventDefault(); video.volume = Math.max(0, video.volume - 0.1); }
    else if (event.key.toLowerCase() === "m") video.muted = !video.muted;
    else if (event.key.toLowerCase() === "f") video.requestFullscreen && video.requestFullscreen();
  });

  return wrapper;
}
