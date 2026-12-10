# Primeros pasos

Character Editor crea recursos SVG para videojuegos, como personajes, objetos y elementos de interfaz, y los anima con huesos 2D. Su disposición es como la de Inkscape y conserva sus atajos, así que quien use Inkscape se sentirá como en casa.

## Tu primer personaje animado

1. **Dibuja las partes.** Pulsa `R` para la herramienta [Rectángulo](tool-shapes.md) y arrastra sobre la página; luego `E` para la Elipse. Haz clic en un color de la paleta inferior para rellenar lo seleccionado, y Shift+clic para definir su trazo.
2. **Agrupa lo que se mueve junto.** Pulsa `S` para el [Selector](tool-select.md), selecciona varios objetos, haz clic derecho sobre ellos y elige Agrupar.
3. **Construye un esqueleto.** Pulsa `J` para la herramienta [Hueso](tool-bone.md) y arrastra de una articulación a la siguiente. Arrastrar desde la punta de un hueso crea un hijo conectado.
4. **Une el dibujo.** Con el Selector, selecciona una parte, haz Shift+clic en su hueso y pulsa `Ctrl+P`. Consulta [Esqueletos y unión](guide-skeleton.md).
5. **Anima.** En la [Línea de tiempo](panel-timeline.md) pulsa Nueva. Ve a un fotograma y, con la herramienta [Pose](tool-pose.md) (`O`), arrastra un hueso: con Clave automática activada, queda una clave ahí. Pulsa Reproducir para verlo.
6. **O genera el movimiento.** Selecciona un objeto y usa Animación ▸ Generar movimiento… para una [onda, una flotación, un pulso o un balanceo](guide-motion.md), sin tener que calcular claves.
7. **Exporta.** Pulsa `Ctrl+Shift+X` para abrir el panel [Exportar](panel-export.md): un GIF, fotogramas o una hoja de sprites para Godot o Unity.

Guarda tu trabajo con `Ctrl+S`. Los proyectos son archivos `.chrproj`.

## Dos modos

- El **modo edición** es donde dibujas y construyes esqueletos.
- El **modo pose** (`Ctrl+Tab`) es donde posas y animas. Posar nunca cambia el dibujo: solo cambia cómo se muestra, y Restablecer pose de unión lo devuelve todo a su sitio.

Elegir una animación en la Línea de tiempo entra en el modo pose. Las herramientas Pose, Zoom, Medir, Deformar con malla y Malla de contorno funcionan ahí; las demás vuelven al modo edición.

## Por dónde seguir

- [La interfaz](interface.md): las partes de la ventana.
- [Menús](menus.md): qué hace cada entrada de menú.
- [Atajos de teclado](shortcuts.md): todos en una página.
- Busca con el cuadro de arriba a la izquierda de esta ventana (`Ctrl+F`).
