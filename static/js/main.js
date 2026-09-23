import { api } from "./api.js";
import { applyAccent, applyTheme } from "./theme.js";
import { el, clear } from "./dom.js";

import { renderDashboard } from "./views/dashboard.js";
import { renderLibrary } from "./views/library.js";
import { renderCreator } from "./views/creator.js";
import { renderPlayer } from "./views/player.js";
import { renderSettings } from "./views/settings.js";
import { renderStats } from "./views/stats.js";
import { renderTrash } from "./views/trash.js";

const NAV_ITEMS = [
  { key: "dashboard", label: "🏠  Inicio" },
  { key: "library", label: "📚  Biblioteca" },
  { key: "creator", label: "🛠️  Crear curso" },
  { key: "stats", label: "📊  Estadísticas" },
  { key: "trash", label: "🗑️  Papelera" },
  { key: "settings", label: "⚙️  Configuración" },
];

const VIEW_TITLES = {
  dashboard: "Inicio",
  library: "Biblioteca",
  creator: "Modo Creador",
  player: "Reproductor",
  stats: "Estadísticas",
  trash: "Papelera",
  settings: "Configuración",
};

const RENDERERS = {
  dashboard: renderDashboard,
  library: renderLibrary,
  creator: renderCreator,
  player: renderPlayer,
  stats: renderStats,
  trash: renderTrash,
  settings: renderSettings,
};

export const appState = {
  currentCourse: null, // curso abierto en Reproductor/Creador
};

const sidebarButtons = {};
const topBarTitle = document.getElementById("top-bar-title");
const viewContent = document.getElementById("view-content");

export function navigate(key, options = {}) {
  const noPad = key === "player" || key === "creator";
  viewContent.className = `view-content${noPad ? " no-pad" : ""}`;
  clear(viewContent);

  Object.entries(sidebarButtons).forEach(([k, btn]) => btn.classList.toggle("active", k === key));
  topBarTitle.textContent = options.title || VIEW_TITLES[key] || "";

  const renderer = RENDERERS[key];
  if (renderer) renderer(viewContent, options);
}

function buildSidebar() {
  const nav = document.getElementById("sidebar-nav");
  for (const item of NAV_ITEMS) {
    const btn = el("button", { class: "sidebar-btn", onclick: () => navigate(item.key) }, item.label);
    sidebarButtons[item.key] = btn;
    nav.appendChild(btn);
  }
}

export function openCourseInPlayer(course) {
  appState.currentCourse = course;
  navigate("player", { title: `Reproduciendo · ${course.title}` });
}

export function openCourseInCreator(course) {
  appState.currentCourse = course;
  navigate("creator", { title: `Modo Creador · ${course.title}` });
}

async function bootstrap() {
  buildSidebar();
  try {
    const settings = await api.getSettings();
    applyTheme(settings.theme);
    applyAccent(settings.accent_color);
  } catch (err) {
    console.error("No se pudo cargar la configuración inicial", err);
  }
  navigate("dashboard");
}

bootstrap();
