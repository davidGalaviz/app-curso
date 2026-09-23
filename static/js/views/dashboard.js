import { api } from "../api.js";
import { el, clear, formatMinutesLabel, escapeHtml } from "../dom.js";
import { openCourseInPlayer } from "../main.js";
import { renderCourseCard } from "../components/courseCard.js";

function statCard(value, label) {
  return el("div", { class: "card stat-card" }, [
    el("div", { class: "stat-value" }, value),
    el("div", { class: "stat-label" }, label),
  ]);
}

export async function renderDashboard(container) {
  container.appendChild(el("h2", { class: "top-bar-title" }, "Buen día 👋"));

  const statsGrid = el("div", { class: "stats-grid mt-16" });
  container.appendChild(statsGrid);

  const continueHeading = el("div", { class: "section-heading mt-16" }, "Continuar donde me quedé");
  const continueList = el("div", { class: "mt-16" });
  container.appendChild(continueHeading);
  container.appendChild(continueList);

  const recentHeading = el("div", { class: "section-heading mt-16" }, "Cursos recientes");
  const recentGrid = el("div", { class: "course-grid mt-16" });
  container.appendChild(recentHeading);
  container.appendChild(recentGrid);

  try {
    const data = await api.getDashboard();

    clear(statsGrid);
    statsGrid.appendChild(statCard(String(data.in_progress_count), "Cursos en progreso"));
    statsGrid.appendChild(statCard(String(data.completed_count), "Cursos completados"));
    statsGrid.appendChild(statCard(formatMinutesLabel(data.minutes_today), "Tiempo estudiado hoy"));

    const goalCard = el("div", { class: "card stat-card" }, [
      el("div", { class: "stat-label" }, `Meta diaria · ${data.goal_minutes} min`),
      el("div", { class: "progress-bar mt-16" }, [
        el("div", {
          class: "progress-bar-fill",
          style: `width:${Math.min((data.minutes_today / Math.max(data.goal_minutes, 1)) * 100, 100)}%`,
        }),
      ]),
    ]);
    statsGrid.appendChild(goalCard);

    clear(continueList);
    if (!data.continue_watching.length) {
      continueList.appendChild(
        el("div", { class: "empty-state" }, "Aún no tienes cursos en progreso. ¡Empieza uno desde la Biblioteca!")
      );
    } else {
      for (const item of data.continue_watching) {
        continueList.appendChild(
          el("div", { class: "card row mb-8", style: "padding:14px 18px; margin-bottom:10px;" }, [
            el("div", { class: "stretch" }, [
              el("div", { class: "card-title" }, item.item_title),
              el("div", { class: "card-subtitle" }, item.course_title),
            ]),
            el(
              "button",
              {
                class: "btn btn-primary",
                onclick: async () => {
                  const course = await api.getCourse(item.course_id);
                  openCourseInPlayer(course);
                },
              },
              "Continuar ▶"
            ),
          ])
        );
      }
    }

    clear(recentGrid);
    for (const course of data.recent_courses) {
      recentGrid.appendChild(renderCourseCard(course, { onOpen: openCourseInPlayer }));
    }
  } catch (err) {
    container.appendChild(el("div", { class: "empty-state" }, `Error cargando el dashboard: ${escapeHtml(err.message)}`));
  }
}
