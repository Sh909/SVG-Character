# Deformar con malla y Malla de contorno

Ambas doblan un objeto o grupo con puntos que arrastras. El dibujo fluye suavemente a través de ellos, y el trazo sigue el borde con su anchura habitual. Los degradados se doblan con la forma, también a través de todos los objetos de un grupo.

El dibujo original sigue igual hasta Aplicar, así que una deformación siempre se puede cambiar o quitar. Un objeto tiene una malla, de un tipo: Quítala para usar la otra herramienta.

Adónde va un cambio de malla depende del modo:

- **En modo pose con una animación,** un movimiento pone clave a la malla en el fotograma actual, así que se anima.
- **Si no,** la deformación permanece.

Una pieza con malla también se puede unir a un hueso: la malla le da forma y el hueso la lleva. Para moverla sin calcular puntos, consulta [Generar movimiento](guide-motion.md).

## Deformar con malla

Atajo: `Shift+M`.

Una rejilla sobre el objeto, para deformaciones amplias como una bandera o un aplastamiento.

Haz clic en un objeto o grupo para ponerle una rejilla, y arrastra sus puntos.

Controles de herramienta:

- **Filas** y **Columnas:** el tamaño de la rejilla. Al cambiarlas, la deformación se conserva tanto como permite la nueva rejilla.
- **Reiniciar:** devuelve todos los puntos al reposo.
- **Aplicar:** incorpora la deformación al dibujo, cuyas formas pasan a ser trazados. La malla y sus claves desaparecen.
- **Quitar:** retira la malla; el dibujo vuelve a como se dibujó.

## Malla de contorno

Atajo: `Shift+K`.

Puntos que colocas tú, para seguir el contorno de una figura.

Haz clic en un objeto o grupo y luego haz clic para colocar puntos. Cerca del contorno se ajustan a él, y una vista previa muestra dónde; dentro del objeto se quedan donde haces clic. La forma pasa exactamente por cada punto, y añadir un punto no cambia la forma, en ningún fotograma.

Controles de herramienta:

- **Puntos** y **Auto:** pone esa cantidad de puntos a lo largo del contorno, primero las esquinas, en lugar de los que haya. En un grupo van alrededor del contorno unido de sus formas.
- **Reiniciar, Aplicar** y **Quitar,** como arriba.

## Teclas, en ambas

| Tecla | Qué hace |
|---|---|
| Shift+clic, o arrastrar alrededor | Selecciona varios puntos. |
| `Ctrl+A` | Selecciona todos los puntos. |
| Flechas | Desplazan los puntos seleccionados. Sin ninguno seleccionado, `Left` y `Right` van a los fotogramas clave. |
| `Ctrl+Left`, `Ctrl+Right` | Recorren los fotogramas. |
| `Delete` | Deformar con malla los devuelve al reposo; Malla de contorno los quita. |
| `Esc` | Deselecciona los puntos, y luego el objeto. |

## Conviene saber

- **Aplicar rechaza un degradado doblado,** porque un trazado no puede contenerlo. Conserva la malla: se muestra y se exporta como se ve.
- **Los recortes y las máscaras no se doblan.**
- **Invertir, Simplificar y Separar quitan la malla,** así que aplícala antes.
- En SVG, un degradado doblado se escribe como bandas planas finas. Consulta [Archivos SVG](guide-svg.md).
