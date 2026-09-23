const BASE = "";

async function request(method, path, body) {
  const opts = { method, headers: {} };
  if (body !== undefined) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(BASE + path, opts);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      detail = data.detail || detail;
    } catch (_) {
      /* respuesta sin cuerpo JSON */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  // Cursos
  listCourses: () => request("GET", "/api/courses"),
  createCourse: (data) => request("POST", "/api/courses", data),
  getCourse: (id) => request("GET", `/api/courses/${id}`),
  updateCourse: (id, data) => request("PUT", `/api/courses/${id}`, data),
  deleteCourse: (id) => request("DELETE", `/api/courses/${id}`),
  getTree: (id) => request("GET", `/api/courses/${id}/tree`),
  recalcProgress: (id) => request("POST", `/api/courses/${id}/recalculate-progress`),
  exportPreflight: (scope, id) =>
    request("GET", `/api/${scope === "course" ? "courses" : scope + "s"}/${id}/export/preflight`),
  exportNode: (scope, id, data) =>
    request("POST", `/api/${scope === "course" ? "courses" : scope + "s"}/${id}/export`, data),

  // Secciones
  createSection: (courseId, data) => request("POST", `/api/courses/${courseId}/sections`, data),
  renameSection: (id, data) => request("PUT", `/api/sections/${id}`, data),
  deleteSection: (id) => request("DELETE", `/api/sections/${id}`),
  duplicateSection: (id) => request("POST", `/api/sections/${id}/duplicate`),
  reorderNodes: (updates) => request("POST", "/api/sections/reorder", { updates }),

  // Lecciones
  createLesson: (sectionId, data) => request("POST", `/api/sections/${sectionId}/lessons`, data),
  getLesson: (id) => request("GET", `/api/lessons/${id}`),
  updateLesson: (id, data) => request("PUT", `/api/lessons/${id}`, data),
  deleteLesson: (id) => request("DELETE", `/api/lessons/${id}`),
  duplicateLesson: (id) => request("POST", `/api/lessons/${id}/duplicate`),

  // Quizzes
  createQuiz: (sectionId, data) => request("POST", `/api/sections/${sectionId}/quizzes`, data),
  getQuiz: (id, forEdit) => request("GET", `/api/quizzes/${id}${forEdit ? "?for_edit=true" : ""}`),
  updateQuiz: (id, data) => request("PUT", `/api/quizzes/${id}`, data),
  deleteQuiz: (id) => request("DELETE", `/api/quizzes/${id}`),
  duplicateQuiz: (id) => request("POST", `/api/quizzes/${id}/duplicate`),

  // Progreso
  getLessonProgress: (lessonId, courseId) => request("GET", `/api/progress/lesson/${lessonId}?course_id=${courseId}`),
  markLessonCompleted: (lessonId, courseId, completed) =>
    request("POST", `/api/progress/lesson/${lessonId}/complete`, { course_id: courseId, completed }),
  saveVideoPosition: (lessonId, courseId, seconds) =>
    request("POST", `/api/progress/lesson/${lessonId}/video-position`, { course_id: courseId, seconds }),
  addTimeSpent: (courseId, itemId, itemType, seconds) =>
    request("POST", "/api/progress/time-spent", { course_id: courseId, item_id: itemId, item_type: itemType, seconds }),
  submitQuizAttempt: (quizId, courseId, answers) =>
    request("POST", `/api/progress/quiz/${quizId}/attempt`, { course_id: courseId, answers }),
  getDashboard: () => request("GET", "/api/progress/dashboard"),

  // Configuración
  getSettings: () => request("GET", "/api/settings"),
  setTheme: (theme) => request("PUT", "/api/settings/theme", { theme }),
  setAccent: (accent_color) => request("PUT", "/api/settings/accent", { accent_color }),
  setStudyMode: (study_view_mode) => request("PUT", "/api/settings/study-mode", { study_view_mode }),
  setDailyGoal: (daily_goal_minutes) => request("PUT", "/api/settings/daily-goal", { daily_goal_minutes }),

  // Estadísticas
  getStats: () => request("GET", "/api/stats"),

  // Papelera
  listTrash: () => request("GET", "/api/trash"),
  restoreTrash: (nodeType, id) => request("POST", `/api/trash/${nodeType}/${id}/restore`),
  purgeTrash: (nodeType, id) => request("DELETE", `/api/trash/${nodeType}/${id}`),
  emptyTrash: () => request("POST", "/api/trash/empty"),

  // Importar
  previewImport: (sourcePath) => request("POST", "/api/import/preview", { source_path: sourcePath }),
  importPackage: (sourcePath, targetCourseId) =>
    request("POST", "/api/import", { source_path: sourcePath, target_course_id: targetCourseId }),

  // Archivos
  browseFiles: (path) => request("GET", `/api/files/browse${path ? "?path=" + encodeURIComponent(path) : ""}`),
  streamUrl: (path) => `/api/files/stream?path=${encodeURIComponent(path)}`,
  downloadUrl: (path, filename) =>
    `/api/files/download?path=${encodeURIComponent(path)}${filename ? "&filename=" + encodeURIComponent(filename) : ""}`,
};
