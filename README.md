# Personal LMS

Plataforma personal de cursos (LMS) para escritorio, construida con **Python 3.11+**
y **PySide6** (Qt). Permite crear, organizar y consumir cursos propios con una
estructura jerárquica ilimitada de secciones, lecciones basadas en bloques y un
sistema de quizzes con varios tipos de pregunta.

Los datos se guardan **localmente en archivos JSON** — no requiere ningún
servidor de base de datos externo. Ver [Almacenamiento](#almacenamiento-json-local)
más abajo.

## Principio central: nunca se copian archivos

Cuando agregas un video, PDF, imagen o archivo adjunto, la aplicación **solo guarda
la ruta absoluta y el nombre del archivo**. Nunca copia, mueve ni duplica el
contenido multimedia: todo sigue apuntando a los archivos originales en tu
computadora. Si mueves o borras el archivo original, la app te avisará que la
ruta ya no es válida en vez de fallar en silencio.

## Requisitos

- Python 3.11 o superior
- Dependencias listadas en `requirements.txt` (solo PySide6 y Pygments — sin
  base de datos externa)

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

## Almacenamiento (JSON local)

No hay que instalar ni levantar nada aparte: al iniciar, la app crea una
carpeta `data/` junto al código (o donde indique `LMS_DATA_DIR`) con un
archivo `.json` por colección:

```
data/
├── courses.json
├── sections.json
├── lessons.json
├── quizzes.json
├── progress.json
└── settings.json
```

Cada archivo es una lista de objetos JSON legible y editable a mano si
alguna vez lo necesitas. Para guardar los datos en otra ubicación (por
ejemplo, una carpeta sincronizada con la nube), define la variable de
entorno `LMS_DATA_DIR` antes de ejecutar:

```bash
# Linux / macOS
export LMS_DATA_DIR="/ruta/a/mis/datos"

# Windows (PowerShell)
$env:LMS_DATA_DIR="C:\Users\tu_usuario\Documents\PersonalLMS"
```

**Respaldo:** como todo vive en archivos de texto plano, hacer una copia de
seguridad es tan simple como copiar la carpeta `data/` completa.

### Cómo funciona por dentro

`database/json_store.py` implementa un motor mínimo que imita el subconjunto
de la API de `pymongo.Collection` que usa el resto de la app (`find_one`,
`find().sort().limit()`, `insert_one`, `update_one` con `$set` y `upsert`,
`replace_one`, `delete_one`, `delete_many`, `count_documents`). Cada colección
se carga completa en memoria al iniciar y se reescribe en disco (con
escritura atómica: archivo temporal + reemplazo) después de cada operación
que la modifica. Esto es deliberadamente simple: pensado para el volumen de
datos de una app de escritorio de un solo usuario, no para concurrencia ni
bases de datos masivas.

Los identificadores (`_id`) ahora son strings (`uuid4().hex`) en vez de
`ObjectId` de MongoDB, pero se comportan igual en el resto del código.

## Estructura del proyecto

```
lms_app/
├── main.py                     Punto de entrada
├── config.py                   Configuración centralizada (ruta de datos, UI)
├── requirements.txt
│
├── models/                     Entidades del dominio (dataclasses)
│   ├── course.py                Course, CourseLevel, CourseStatus
│   ├── section.py                Section (nodo del árbol jerárquico)
│   ├── lesson.py                  Lesson, ContentBlock, BlockType
│   ├── quiz.py                     Quiz, Question, QuestionType, QuizSettings
│   └── progress.py                  Progress, ItemType
│
├── database/
│   ├── json_store.py            Motor de almacenamiento JSON (Collection, Cursor, JsonStore)
│   ├── connection.py            Conexión singleton (LocalConnection) al almacenamiento
│   └── repositories/            Capa de acceso a datos (un repo por colección)
│       ├── base_repository.py    CRUD genérico reutilizable
│       ├── course_repository.py
│       ├── section_repository.py
│       ├── lesson_repository.py
│       ├── quiz_repository.py
│       ├── progress_repository.py
│       └── settings_repository.py
│
├── services/                   Lógica de negocio (independiente de la UI)
│   ├── course_service.py        Árbol jerárquico, CRUD de estructura, progreso agregado
│   ├── progress_service.py       Tiempo estudiado, meta diaria, "continuar donde me quedé"
│   ├── quiz_service.py            Calificación de quizzes por tipo de pregunta
│   └── media_service.py            Validación de rutas, apertura de adjuntos (nunca copia)
│
├── ui/
│   ├── theme/
│   │   ├── colors.py             Paleta de colores centralizada
│   │   ├── theme_manager.py       Aplica y persiste el tema oscuro/claro elegido
│   │   ├── dark_theme.qss         Hoja de estilos oscura (Notion/Linear/Discord-like)
│   │   └── light_theme.qss        Hoja de estilos clara
│   ├── widgets/                 Componentes reutilizables
│   │   ├── sidebar.py
│   │   ├── course_card.py
│   │   ├── tree_explorer.py       Árbol jerárquico ilimitado (modo creador)
│   │   ├── block_widgets.py        Bloques del editor de lecciones (drag & drop)
│   │   ├── video_player_widget.py   Reproductor de video (ruta original, pantalla completa real)
│   │   ├── pdf_viewer_widget.py      Visor de PDF integrado
│   │   ├── quiz_widgets.py            Widgets de respuesta por tipo de pregunta
│   │   └── toast.py                    Notificaciones flotantes de feedback
│   ├── views/                   Pantallas principales
│   │   ├── dashboard_view.py
│   │   ├── library_view.py
│   │   ├── course_editor_view.py   Modo Creador (árbol + editores)
│   │   ├── lesson_editor_view.py
│   │   ├── quiz_editor_view.py
│   │   ├── player_view.py           Modo Estudiante (consumo + quizzes)
│   │   └── settings_view.py
│   └── windows/
│       └── main_window.py       Ventana principal: sidebar + navegación
│
└── utils/
    └── helpers.py               Sombras, formateo de tiempo, truncado de texto
```

## Colecciones (archivos JSON)

| Colección  | Propósito                                                        |
|------------|-------------------------------------------------------------------|
| `courses`  | Metadatos de cada curso (título, categoría, nivel, progreso, etc.) |
| `sections` | Nodos del árbol jerárquico (`course_id`, `parent_id`, `order`)     |
| `lessons`  | Lecciones con su lista de bloques de contenido                    |
| `quizzes`  | Quizzes con preguntas y configuración                             |
| `progress` | Avance por item (lección/quiz): completado, posición, intentos    |
| `settings` | Preferencias clave/valor (meta diaria de estudio, tema visual)    |

Las lecciones y quizzes cuelgan de una sección vía `section_id`, lo que
permite intercalarlos libremente dentro de cualquier nodo del árbol.

## Novedades recientes

- **Migración de MongoDB a JSON local**: ya no se requiere ningún servidor de
  base de datos; todo se guarda en archivos `.json` junto al código (o donde
  indique `LMS_DATA_DIR`). Ver [Almacenamiento](#almacenamiento-json-local).
- **Pantalla completa del video corregida**: reparenta el reproductor en una
  ventana dedicada que sí ocupa toda la pantalla y se cierra con `Esc`, doble
  clic o el botón de salir.
- **Barra de progreso del video en tiempo real**: temporizador de respaldo que
  refresca el tiempo transcurrido cada 250 ms.
- **Notificaciones (toasts)**: feedback visual no intrusivo (verde = éxito,
  rojo = error, ámbar = advertencia) tras guardar, crear, renombrar, duplicar,
  eliminar o completar contenido.
- **Modo claro**: se cambia desde Configuración o con el botón ☀️/🌙 de la
  barra superior; la preferencia persiste entre sesiones.
- **Hover más visible**: cursor de mano y bordes/color de acento marcados en
  botones, ítems de árbol, checkboxes y radios.

## Estado actual y próximos pasos sugeridos

Este proyecto entrega una base completa y funcional: arquitectura en capas,
modelos tipados, árbol jerárquico sin límite de profundidad, editor de bloques
con 9 tipos de contenido, sistema de quizzes con 6 tipos de pregunta,
reproducción de video/PDF/imagen desde rutas externas, seguimiento de
progreso y un dashboard funcional — todo con almacenamiento local en JSON y
temas oscuro/claro.

La capa de datos y lógica de negocio (`database/`, `services/`, `models/`) se
probó de forma aislada en este entorno (sin PySide6 instalado) con un script
de integración: creación de curso, árbol jerárquico multinivel, edición de
bloques, calificación de quiz, progreso agregado y borrado en cascada — todo
funcionó correctamente sobre el nuevo almacenamiento JSON.

Ideas para seguir puliendo según tu uso real:
- Miniaturas automáticas de video (requeriría un backend de extracción de frames).
- Editor de texto enriquecido más avanzado (actualmente usa el `QTextEdit` nativo de Qt).
- Exportar/importar la carpeta `data/` completa desde la UI (hoy es manual).
- Atajos de teclado para el reproductor (espacio para pausar, flechas para saltar).
- Animaciones de transición entre vistas si buscas un pulido visual adicional.
