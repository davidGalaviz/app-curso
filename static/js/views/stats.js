import { api } from "../api.js";
import { el, formatHoursMinutes, formatMinutesLabel } from "../dom.js";

export async function renderStats(container) {
  container.appendChild(el("h2", { class: "top-bar-title" }, "📊 Estadísticas"));
  const stats = await api.getStats();

  const grid = el("div", { class: "stats-grid mt-16" });
  grid.appendChild(statCard(formatHoursMinutes(stats.total_time_seconds), "Tiempo total estudiado"));
  grid.appendChild(statCard(`${stats.current_streak_days} 🔥`, "Racha actual (días)"));
  grid.appendChild(statCard(String(stats.longest_streak_days), "Racha más larga (días)"));
  grid.appendChild(statCard(String(stats.total_lessons_completed), "Lecciones completadas"));
  grid.appendChild(statCard(String(stats.total_quizzes_passed), "Quizzes aprobados"));
  grid.appendChild(statCard(formatBestDay(stats.best_day), "Mejor día"));
  container.appendChild(grid);

  container.appendChild(el("div", { class: "section-heading mt-16" }, "Últimos 14 días"));
  const chartCard = el("div", { class: "card mt-16", style: "padding:18px;" });
  chartCard.appendChild(renderChart(stats.daily_minutes_last_14_days));
  container.appendChild(chartCard);

  container.appendChild(el("div", { class: "section-heading mt-16" }, "Por curso"));
  const list = el("div", { class: "mt-16" });
  if (!stats.per_course.length) {
    list.appendChild(el("div", { class: "empty-state" }, "Todavía no hay actividad registrada en ningún curso."));
  } else {
    for (const course of stats.per_course) list.appendChild(renderCourseRow(course));
  }
  container.appendChild(list);
}

function statCard(value, label) {
  return el("div", { class: "card stat-card" }, [
    el("div", { class: "stat-value" }, value),
    el("div", { class: "stat-label" }, label),
  ]);
}

function formatBestDay(bestDay) {
  if (!bestDay) return "—";
  const date = new Date(bestDay.date);
  const label = isNaN(date) ? bestDay.date : `${String(date.getDate()).padStart(2, "0")}/${String(date.getMonth() + 1).padStart(2, "0")}`;
  return `${label} (${formatMinutesLabel(bestDay.seconds / 60)})`;
}

function renderChart(daily) {
  const svgWidth = 700;
  const svgHeight = 140;
  const maxValue = Math.max(...daily.map((d) => d.minutes), 1);
  const barWidth = svgWidth / daily.length - 4;

  const bars = daily
    .map((d, i) => {
      const x = i * (barWidth + 4);
      const height = Math.max((d.minutes / maxValue) * 100, 2);
      const y = 110 - height;
      const date = new Date(d.date);
      const label = isNaN(date) ? "" : `${String(date.getDate()).padStart(2, "0")}/${String(date.getMonth() + 1).padStart(2, "0")}`;
      return `
        <rect x="${x}" y="10" width="${barWidth}" height="100" rx="3" fill="rgba(255,255,255,0.08)"></rect>
        <rect x="${x}" y="${y}" width="${barWidth}" height="${height}" rx="3" fill="var(--accent)"></rect>
        <text x="${x + barWidth / 2}" y="128" font-size="9" fill="var(--text-secondary)" text-anchor="middle">${label}</text>
      `;
    })
    .join("");

  const wrapper = el("div", {});
  wrapper.innerHTML = `<svg viewBox="0 0 ${svgWidth} 140" style="width:100%; height:140px;">${bars}</svg>`;
  return wrapper;
}

function renderCourseRow(course) {
  return el("div", { class: "card mb-8", style: "padding:14px 16px;" }, [
    el("div", { class: "row" }, [
      el("div", { class: "card-title stretch" }, course.title),
      el("div", { class: "card-subtitle" }, formatHoursMinutes(course.time_spent_seconds)),
    ]),
    el("div", { class: "progress-bar mt-16" }, [
      el("div", { class: "progress-bar-fill", style: `width:${course.progress_percent}%` }),
    ]),
    el(
      "div",
      { class: "card-subtitle mt-16" },
      `${course.lessons_completed}/${course.lessons_total} lecciones · ${course.quizzes_passed}/${course.quizzes_total} quizzes aprobados`
    ),
  ]);
}
