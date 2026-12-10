# Esqueletos y unión

Un documento puede tener varios esqueletos independientes. En **modo edición** dibujas y los construyes con la [herramienta Hueso](tool-bone.md); en **modo pose** (`Ctrl+Tab`) los posas con la [herramienta Pose](tool-pose.md). Posar nunca cambia el dibujo, y Esqueleto ▸ Restablecer pose de unión lo devuelve todo a su sitio.

## Unión rígida

Para partes que no se doblan, como un antebrazo.

Con el Selector, selecciona los objetos o grupos, haz Shift+clic en el hueso y pulsa `Ctrl+P` (Esqueleto ▸ Unir al hueso), o usa el panel [Huesos](panel-bones.md). Desunir del hueso los libera.

Antes, mueve el centro de rotación a la articulación: consulta el [Selector](tool-select.md).

## Unión suave

Para una forma continua, como un brazo entero o una cola.

Selecciona la forma y pulsa `Ctrl+Alt+P` (Esqueleto ▸ Unir suave al esqueleto). Todos los huesos del esqueleto del hueso seleccionado, o del único que haya, la doblan. Los pesos son automáticos, por la distancia a los huesos en reposo, así que editar el dibujo nunca los estropea, y no hacen falta nodos adicionales.

## Conviene saber

- Las poses y las claves se guardan relativas a la pose de reposo, así que mover u orientar un hueso en modo edición después de animar se traslada a todas las claves.
- Desagrupar un grupo unido a un hueso une en su lugar cada uno de sus hijos.
- La exportación SVG escribe lo que ves, posado en modo pose. El esqueleto en sí se guarda en el proyecto `.chrproj`.
- Los proyectos guardados con versiones antiguas se convierten al abrirlos y se ven igual. Una vez guardados de nuevo, ya no se abren en esas versiones antiguas.
