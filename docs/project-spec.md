# Proyecto: Editor SVG de personajes con animación por huesos (Python + PySide6)

> Especificación original del usuario (texto fuente, en español). Las decisiones
> tomadas después están en `docs/decisions.md` y el estado actual en `CLAUDE.md`.

## Objetivo general
Aplicación de escritorio para crear gráficos vectoriales para videojuegos: personajes, objetos, props y elementos de interfaz. Los personajes se animan con esqueletos 2D. El usuario los coloca en una pose distinta en cada frame y las secuencias se exportan como PNG. Más adelante se añadirá un servidor MCP para que Claude pueda usar las herramientas del editor.

En esta etapa SOLO desarrollaremos las fases 1 a 3: editor vectorial básico, trazados y SVG, y esqueleto. Aun así, diseña la arquitectura pensando en las fases futuras (animación por frames, exportación PNG y sprite sheets, servidor MCP, uso sin interfaz desde la línea de comandos), para no tener que reescribir el núcleo después.

## Entorno de desarrollo
- Editor: Visual Studio Code. Trabajamos desde su terminal integrada.
- Sistema: Windows. Usa comandos y rutas compatibles con PowerShell, y que el proyecto también funcione en Mac y Linux.

## Referencia: archivos de Inkscape
Ruta: `reference/inkscape/inkscape-master/` (código C++). La biblioteca Python `inkex` está en la instalación: `C:\Program Files\Inkscape\share\inkscape\extensions\inkex`.
- Úsalos como referencia de algoritmos y diseño:
  - `share/extensions/` y la biblioteca `inkex`, en Python: parseo de SVG, atributo `d` de los trazados, transformaciones, estilos y Bézier.
  - `src/ui/tools/`: comportamiento de la pluma, el lápiz, los nodos, las formas y la selección.
  - `src/object/`, `src/2geom` / lib2geom: modelo de objetos y geometría.
- Inkscape tiene licencia GPL. NO copies código literal: reimplementa con tu propio código. Si en algún caso crees que conviene copiar algo, pregúntame antes.
- Antes de implementar cada herramienta, revisa cómo la resuelve Inkscape y resume brevemente el enfoque que vas a seguir.
- Si la carpeta de Inkscape se copia dentro del proyecto, debe ir en `reference/` y estar excluida en `.gitignore`.

## Stack técnico
- Python 3.12 o superior, PySide6 (Qt 6).
- Entorno y dependencias con `uv` (`pyproject.toml`, entorno virtual en `.venv`).
- Interfaz con QGraphicsView / QGraphicsScene para el lienzo, y QPainterPath para el renderizado y las operaciones booleanas.
- Formato de proyecto en JSON. Modelos con dataclasses o pydantic: propón cuál.
- SVG: parser y escritor propios basados en `lxml`. Puedes proponer una biblioteca como `svgelements` para el parseo de trazados si la justificas.
- Tests con `pytest` y `pytest-qt`. Estilo y lint con `ruff`. Type hints en todo el código.

## Estructura de carpetas
Usa esta estructura como base (layout `src/`). Si propones cambios, explica por qué antes de aplicarlos.

```
character-editor/
├── .vscode/
│   ├── settings.json        # intérprete .venv, ruff como formateador, formato al guardar, pytest
│   ├── launch.json          # depurar la app, el archivo de test actual y todos los tests
│   ├── tasks.json           # tareas: ejecutar app, tests, lint
│   └── extensions.json      # extensiones recomendadas: Python, Pylance, Ruff, Python Debugger
├── reference/               # archivos de Inkscape (excluido en .gitignore)
├── src/
│   └── chareditor/
│       ├── __init__.py
│       ├── __main__.py      # permite ejecutar: python -m chareditor
│       ├── app.py           # creación de QApplication y ventana principal
│       ├── core/            # SIN dependencias de QtWidgets
│       │   ├── document.py      # Document, Layer, Group, árbol de nodos
│       │   ├── elements.py      # Path, Rect, Ellipse, Polygon, Text
│       │   ├── style.py         # relleno, trazo, degradados, colores
│       │   ├── ids.py           # generación de ids estables
│       │   ├── geometry/
│       │   │   ├── transform.py     # matrices afines 2D
│       │   │   ├── bezier.py        # segmentos, evaluación, subdivisión
│       │   │   ├── path.py          # modelo de trazado: subtrazados y nodos
│       │   │   ├── fitting.py       # simplificación y ajuste de curvas (lápiz)
│       │   │   └── boolean.py       # operaciones booleanas
│       │   ├── commands/
│       │   │   ├── base.py          # clase Command
│       │   │   ├── history.py       # pila de deshacer y rehacer
│       │   │   ├── document_cmds.py # crear, borrar, transformar, estilo, orden Z
│       │   │   ├── path_cmds.py     # edición de nodos
│       │   │   └── skeleton_cmds.py # huesos, uniones, poses
│       │   ├── skeleton/
│       │   │   ├── bone.py
│       │   │   ├── skeleton.py      # jerarquía y FK
│       │   │   ├── pose.py          # bind pose y pose actual
│       │   │   └── binding.py       # unión rígida de piezas a huesos
│       │   ├── svg/
│       │   │   ├── path_data.py     # parser y escritor del atributo d
│       │   │   ├── importer.py      # SVG → Document
│       │   │   └── exporter.py      # Document → SVG
│       │   └── project/
│       │       └── serializer.py    # guardar y abrir .chrproj (JSON)
│       ├── render/
│       │   ├── painter.py       # dibuja el Document con QPainter
│       │   └── offscreen.py     # renderizado sin ventana a QImage
│       ├── tools/
│       │   ├── base.py          # interfaz Tool y eventos de puntero
│       │   ├── select_tool.py
│       │   ├── rect_tool.py
│       │   ├── ellipse_tool.py
│       │   ├── polygon_tool.py
│       │   ├── pen_tool.py
│       │   ├── pencil_tool.py
│       │   ├── node_tool.py
│       │   ├── bone_tool.py
│       │   └── pose_tool.py
│       ├── ui/
│       │   ├── main_window.py
│       │   ├── actions.py       # acciones y atajos de teclado
│       │   ├── toolbar.py
│       │   ├── canvas/
│       │   │   ├── view.py          # QGraphicsView: zoom, desplazamiento, eventos
│       │   │   ├── scene_sync.py    # sincroniza el modelo con los QGraphicsItem
│       │   │   ├── viewport.py      # conversión de coordenadas pantalla ↔ documento
│       │   │   ├── overlays.py      # caja de transformación, nodos, huesos
│       │   │   ├── grid.py
│       │   │   ├── rulers.py
│       │   │   └── snapping.py
│       │   ├── panels/
│       │   │   ├── properties_panel.py
│       │   │   ├── layers_panel.py
│       │   │   ├── bones_panel.py
│       │   │   └── color_panel.py
│       │   └── resources/
│       │       └── icons/
│       ├── animation/       # FUTURO: frames, línea de tiempo, interpolación (solo __init__.py)
│       ├── export/          # FUTURO: PNG por frame y sprite sheets (solo __init__.py)
│       ├── cli/             # FUTURO: exportación por línea de comandos (solo __init__.py)
│       └── mcp_server/      # FUTURO: servidor MCP para Claude (solo __init__.py)
├── tests/
│   ├── conftest.py
│   ├── core/            # tests del modelo, geometría, comandos, SVG, esqueleto
│   ├── tools/           # tests de herramientas con eventos simulados
│   ├── ui/              # tests de interfaz con pytest-qt
│   └── fixtures/
│       ├── svg/         # SVG de ejemplo para importar
│       └── projects/    # proyectos .chrproj de ejemplo
├── docs/
│   └── architecture.md
├── .gitignore           # .venv, __pycache__, reference/, .pytest_cache, .ruff_cache
├── CLAUDE.md
├── README.md
└── pyproject.toml       # dependencias, configuración de ruff y pytest, script "chareditor"
```

## Arquitectura
- El modelo de documento (`core/`) es la fuente de verdad. Es un árbol: Document → Layer → Group → elementos. Cada nodo tiene un id estable, un nombre, una transformación, un estilo, y flags de visible y bloqueado.
- `core/` no puede depender de QtWidgets. Puede usar QtGui (QPainterPath, QTransform) solo si está justificado.
- Los QGraphicsItem son solo la vista: `scene_sync.py` los sincroniza con el modelo y no guardan estado propio.
- Todo cambio en el documento pasa por comandos con deshacer y rehacer. Ni la interfaz ni el futuro servidor MCP modifican el modelo directamente.
- Las herramientas son máquinas de estado que reciben eventos de puntero en coordenadas de documento, para poder probarlas sin interfaz.
- El documento debe poder cargarse, modificarse y renderizarse sin abrir ninguna ventana (plataforma Qt `offscreen`).

---

## FASE 1: Base del editor
- Crear la estructura de carpetas, `pyproject.toml`, la configuración de `.vscode/`, `.gitignore`, `README.md` y `CLAUDE.md`. Inicializar git.
- La app arranca con `uv run chareditor` y también con F5 desde VS Code.
- Ventana principal con lienzo, barra de herramientas, panel de propiedades y barra de estado (coordenadas del cursor y zoom).
- Lienzo: zoom con la rueda centrado en el cursor, desplazamiento con el botón central o con espacio + arrastrar, área de documento con tamaño configurable y fondo de tablero para la transparencia.
- Cuadrícula y reglas, ambas opcionales.
- Herramientas de forma: rectángulo (con esquinas redondeadas), elipse y polígono o estrella. Con Shift se mantienen las proporciones.
- Selección: clic, selección por rectángulo, Shift para añadir. Caja de transformación con tiradores para mover, escalar y rotar. Con Shift se mantienen las proporciones o la rotación salta en pasos de 15°.
- Relleno y trazo: color con transparencia, grosor y opción "sin relleno" o "sin trazo".
- Panel de propiedades: posición, tamaño, rotación, colores y grosor del elemento seleccionado.
- Deshacer y rehacer (Ctrl+Z, Ctrl+Y / Ctrl+Shift+Z), copiar, pegar, duplicar (Ctrl+D) y eliminar.
- Orden Z: subir, bajar, traer al frente, enviar al fondo.
- Guardar y abrir en formato de proyecto propio (`.chrproj`, JSON). Aviso de cambios sin guardar al cerrar.
- Tests: comandos y deshacer, transformaciones, serialización (ida y vuelta).

## FASE 2: Trazados y SVG
- Modelo de trazado Bézier propio: subtrazados, nodos con tipos (esquina, suave, simétrico) y segmentos de recta, cúbicos y cuadráticos. Conversión a QPainterPath para renderizar.
- Herramienta pluma: clic para nodos de esquina, arrastrar para crear curvas, cerrar el trazado haciendo clic en el primer nodo, Enter o Esc para terminar.
- Herramienta lápiz a mano alzada, con simplificación y ajuste de curvas.
- Herramienta de edición de nodos: mover nodos y manejadores, añadir y eliminar nodos, cambiar el tipo de nodo, seleccionar varios nodos y unir o separar subtrazados.
- Convertir formas en trazados.
- Operaciones booleanas (unión, diferencia, intersección).
- Degradados lineales y radiales en el relleno. Extremos y uniones de línea en el trazo.
- Agrupar y desagrupar.
- Panel de capas: árbol de capas y grupos, renombrar, reordenar arrastrando, mostrar u ocultar, bloquear.
- Snapping a la cuadrícula, a nodos y a los bordes de otros objetos.
- Importar SVG: rutas (comandos completos del atributo `d`), formas básicas, grupos, transformaciones, estilos inline y atributos de presentación, y degradados. Lo que no se soporte se ignora con un aviso, sin romper la carga.
- Exportar SVG estándar que se abra correctamente en Inkscape y en los navegadores.
- Tests: parser del atributo `d`, ida y vuelta de SVG, operaciones de nodos y booleanas.

## FASE 3: Esqueleto (rigging)
- Modelo de esqueleto: Skeleton → Bone, con id, nombre, padre, longitud, posición y rotación locales, y color.
- Separar la pose de reposo (bind pose) de la pose actual. Calcular las transformaciones globales recorriendo la jerarquía (FK) en `core/skeleton`, sin depender de la jerarquía de QGraphicsItem, para que funcione también sin interfaz.
- Herramienta para crear huesos: clic y arrastrar crea un hueso. Si se empieza en la punta de otro hueso, el nuevo queda como hijo suyo.
- Modo pose: seleccionar un hueso y rotarlo arrastrando, con todos sus hijos siguiéndolo. El hueso raíz también se puede mover.
- Unión rígida: asignar un elemento o grupo a un hueso. La pieza guarda su transformación relativa al hueso en la pose de reposo y lo sigue al posarlo.
- Pivote editable en cada pieza, para colocar bien articulaciones como codos u hombros.
- Panel de jerarquía de huesos: árbol, renombrar, cambiar el padre, eliminar y ver qué piezas tiene asignadas cada hueso.
- Huesos dibujados sobre el lienzo con la forma típica de rombo, y un interruptor para mostrarlos u ocultarlos.
- Alternar entre modo edición (modificar el arte y la pose de reposo) y modo pose.
- Botón "volver a pose de reposo".
- Guardar el esqueleto y las uniones dentro del proyecto.
- Prepara el modelo para el futuro: animaciones con frames y poses, interpolación, IK y deformación con pesos (skinning). No los implementes todavía, pero que el diseño los permita.
- Tests: FK con jerarquías de varios niveles, uniones que siguen al hueso, ida y vuelta de serialización.

---

## Forma de trabajo
1. Antes de escribir código: revisa las partes relevantes de Inkscape, revisa la estructura de carpetas propuesta, sugiere ajustes si los ves necesarios y lista las dependencias con sus versiones. Espera mi aprobación.
2. Escribe el `CLAUDE.md` (decisiones, convenciones, estructura y comandos para ejecutar la app, los tests y el lint), los comentarios del código y los mensajes de commit en inglés. Conmigo habla en español.
3. Trabaja una fase cada vez, en pasos pequeños. Al terminar cada paso, la app debe arrancar y los tests deben pasar.
4. Al terminar cada fase: ejecuta todos los tests y `ruff`, resume qué se hizo y qué falta, actualiza el `CLAUDE.md` con el estado y el siguiente paso, y haz un commit. Espera a que yo lo pruebe antes de pasar a la siguiente fase.
5. Si hay una decisión importante o algo ambiguo (dependencias, formato de archivo, comportamiento de una herramienta), pregúntame antes de seguir.
