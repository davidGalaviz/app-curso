# Personal LMS · Web

Versión web de Personal LMS — **ya no usa PySide6**. Es una app de escritorio
disfrazada de app web: un servidor local (FastAPI) corre en tu propia
computadora y una interfaz de navegador (HTML/CSS/JS puro, sin frameworks ni
paso de compilación) se conecta a él. Como el servidor corre en tu máquina,
sigue teniendo acceso directo a tu sistema de archivos — por eso puede seguir
cumpliendo el principio central de la app: **nunca copiar** videos/PDFs/
imágenes, solo referenciar su ruta absoluta.

## Requisitos

- Python 3.11+
- Un navegador moderno (Chrome, Edge, Firefox, Safari)

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Ejecutar

```bash
python main.py
```

Luego abre **http://127.0.0.1:8000** en el navegador. El servidor debe seguir
corriendo mientras uses la app (es tu "backend" local, como antes lo era el
proceso de PySide6).

## Arquitectura

```
lms_web/
├── main.py                 Arranca FastAPI + sirve el frontend estático
├── config.py                Configuración (ruta de datos JSON)
├── requirements.txt
│
├── models/                 SIN CAMBIOS respecto a la versión de escritorio
├── database/                (dataclasses + almacenamiento JSON local)
├── services/                 (lógica de negocio: cursos, progreso, quizzes,
│                               estadísticas, papelera, export/import)
├── theme/
│   └── accents.py            Paleta de colores de acento (portado de ui/theme)
│
├── api/                     Backend HTTP (FastAPI), un router por dominio
│   ├── courses.py            CRUD de cursos + exportar
│   ├── sections.py            CRUD de secciones + papelera + exportar
│   ├── lessons.py              CRUD de lecciones (con bloques) + exportar
│   ├── quizzes.py               CRUD de quizzes (con preguntas)
│   ├── progress.py               Completar lecciones, posición de video,
│   │                               tiempo estudiado, calificar quizzes, dashboard
│   ├── settings.py                Tema, acento, modo de estudio, meta diaria
│   ├── stats.py                    Estadísticas agregadas
│   ├── trash.py                     Papelera
│   ├── files.py                      Navegar carpetas + streaming/descarga
│   ├── import_router.py               Importar paquetes de curso
│   └── serializers.py                  dataclasses -> JSON
│
└── static/                  Frontend (HTML/CSS/JS vanilla, sin build step)
    ├── index.html
    ├── css/style.css          Variables CSS = el mismo sistema de temas Qt
    └── js/
        ├── main.js             Shell de la app: sidebar + enrutador de vistas
        ├── api.js               Cliente HTTP (fetch) de toda la API
        ├── theme.js, dom.js, toast.js, modal.js, fileBrowser.js
        ├── views/                Una vista por sección de la app
        └── components/            Piezas reutilizables (árbol, editor de
                                     bloques/preguntas, tarjetas, export/import)
```

**Lo que NO cambió**: `models/`, `database/` y `services/` son exactamente
los mismos que en la versión de escritorio — ya estaban completamente
desacoplados de PySide6, así que la migración fue "solo" construirles una
nueva capa de presentación (API HTTP + navegador) en vez de widgets de Qt.

## Cómo se resolvieron las particularidades de PySide6

- **Nunca copiar archivos**: en vez de un `<input type="file">` de HTML (que
  subiría una copia del archivo al servidor), hay un explorador de archivos
  propio (`GET /api/files/browse`) que navega el sistema de archivos real del
  servidor y solo transmite la ruta elegida.
- **Reproducción de video/PDF**: se sirven con `GET /api/files/stream`
  (soporta `Range` para que el `<video>` de HTML pueda buscar/saltar), leyendo
  directamente desde la ruta original — nunca se copia el archivo.
- **Pantalla completa y atajos de teclado del video**: se usa el `<video>`
  nativo de HTML5 con sus controles y su fullscreen nativo del navegador
  (soluciona de raíz el bug de pantalla completa que tenía la versión de
  escritorio), más un pequeño listener de teclado para espacio/flechas/M/F.
- **Temas y color de acento**: el sistema de tokens `{{ACCENT}}` de las hojas
  de estilo Qt se migró directamente a variables CSS (`--accent`,
  `--accent-rgb`, etc.), aplicadas con JS al elegir un color.
- **Exportar/importar, papelera, estadísticas**: sin cambios de lógica —
  son los mismos servicios de Python, solo expuestos por endpoints HTTP.

## Simplificaciones respecto a la versión de escritorio

- **Progreso de exportación/importación**: en la versión web la petición
  HTTP se queda esperando hasta que termina (con un modal "Exportando…"),
  en vez de la barra de progreso en tiempo real con hilos que tenía la
  versión de escritorio. Para cursos con muchos archivos grandes puede
  tardar un poco con la pestaña "ocupada" en ese modal.
- **Reordenar arrastrando (drag & drop)** en el árbol del Modo Creador no
  está implementado en esta versión (sí existe el endpoint
  `POST /api/sections/reorder` para agregarlo después); por ahora el orden
  se controla creando/moviendo elementos uno por uno.

## Probado en este entorno

Sin navegador disponible aquí para una prueba visual completa, pero sí se
validó exhaustivamente el backend real (arrancando el servidor y llamando
la API por HTTP): crear/editar cursos con estructura anidada, bloques de
lección de todos los tipos, quizzes con calificación, progreso y dashboard,
papelera con cascada, estadísticas, exportar/importar (curso completo y
parcial) incluyendo streaming de video con `Range` requests reales. Se
recomienda probar la interfaz en un navegador real y avisar si algo no se
ve como se espera.
