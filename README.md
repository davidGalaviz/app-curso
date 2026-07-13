# Personal LMS

Plataforma personal de cursos (LMS) para escritorio, construida con **Python 3.11+**,
**PySide6** (Qt) y **MongoDB**. Permite crear, organizar y consumir cursos propios con
una estructura jerárquica ilimitada de secciones, lecciones basadas en bloques y
un sistema de quizzes con varios tipos de pregunta.

## Principio central: nunca se copian archivos

Cuando agregas un video, PDF, imagen o archivo adjunto, la aplicación **solo guarda
la ruta absoluta y el nombre del archivo** en MongoDB. Nunca copia, mueve ni
duplica el contenido multimedia: todo sigue apuntando a los archivos originales
en tu computadora. Si mueves o borras el archivo original, la app te avisará
que la ruta ya no es válida en vez de fallar en silencio.

## Requisitos

- Python 3.11 o superior
- Una instancia de MongoDB accesible (local o remota)
- Dependencias listadas en `requirements.txt`

## Instalación

```bash
python -m venv .venv
source .venv/bin/activate   # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Configuración de MongoDB

Por defecto la app se conecta a `mongodb://localhost:27017` y usa la base de
datos `personal_lms`. Puedes cambiarlo con variables de entorno antes de
ejecutar:

```bash
# Linux / macOS
export LMS_MONGO_URI="mongodb://usuario:password@host:27017"
export LMS_MONGO_DB="personal_lms"

# Windows (PowerShell)
$env:LMS_MONGO_URI="mongodb://usuario:password@host:27017"
$env:LMS_MONGO_DB="personal_lms"
```

## Ejecutar

```bash
python main.py
```

Al iniciar, la app valida la conexión a MongoDB y crea automáticamente los
índices necesarios (`database/connection.py::_ensure_indexes`).

## Estructura del proyecto

```
lms_app/
├── main.py                     Punto de entrada
├── config.py                   Configuración centralizada (Mongo, UI, rutas)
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
│   ├── connection.py            Conexión singleton a MongoDB + índices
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
│   │   └── dark_theme.qss         Hoja de estilos oscura (Notion/Linear/Discord-like)
│   ├── widgets/                 Componentes reutilizables
│   │   ├── sidebar.py
│   │   ├── course_card.py
│   │   ├── tree_explorer.py       Árbol jerárquico ilimitado (modo creador)
│   │   ├── block_widgets.py        Bloques del editor de lecciones (drag & drop)
│   │   ├── video_player_widget.py   Reproductor de video (ruta original)
│   │   ├── pdf_viewer_widget.py      Visor de PDF integrado
│   │   └── quiz_widgets.py            Widgets de respuesta por tipo de pregunta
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

## Colecciones de MongoDB

| Colección  | Propósito                                                        |
|------------|-------------------------------------------------------------------|
| `courses`  | Metadatos de cada curso (título, categoría, nivel, progreso, etc.) |
| `sections` | Nodos del árbol jerárquico (`course_id`, `parent_id`, `order`)     |
| `lessons`  | Lecciones con su lista de bloques de contenido                    |
| `quizzes`  | Quizzes con preguntas y configuración                             |
| `progress` | Avance por item (lección/quiz): completado, posición, intentos    |
| `settings` | Preferencias clave/valor (ej. meta diaria de estudio)             |

Todas las referencias entre colecciones usan `ObjectId`. Las lecciones y
quizzes cuelgan de una sección vía `section_id`, lo que permite intercalarlos
libremente dentro de cualquier nodo del árbol.

## Estado actual y próximos pasos sugeridos

Este proyecto entrega una base completa y funcional: arquitectura en capas,
modelos tipados, árbol jerárquico sin límite de profundidad, editor de bloques
con 9 tipos de contenido, sistema de quizzes con 6 tipos de pregunta,
reproducción de video/PDF/imagen desde rutas externas, seguimiento de
progreso y un dashboard funcional, todo con un tema oscuro moderno.

Ideas para seguir puliendo según tu uso real:
- Miniaturas automáticas de video (requeriría un backend de extracción de frames).
- Editor de texto enriquecido más avanzado (actualmente usa el `QTextEdit` nativo de Qt).
- Sincronización/backup de la base de datos.
- Atajos de teclado para el reproductor (espacio para pausar, flechas para saltar).
- Animaciones de transición entre vistas (Qt `QPropertyAnimation`) si buscas
  un pulido visual adicional más allá del tema QSS.
