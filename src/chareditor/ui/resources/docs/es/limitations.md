# Limitaciones conocidas

## Mallas

- Los recortes y las máscaras no se doblan.
- La anchura de trazo se mantiene constante.
- Aplicar rechaza un degradado doblado.
- Invertir, Simplificar y Separar quitan la malla: aplícala antes.
- La herramienta Nodo edita los nodos en reposo.
- Los puntos de malla aún no pueden seguir a los huesos.

## Huesos

- Con Unir suave, los dobleces de más de unos 120° pellizcan la forma.
- Los degradados, los recortes y las máscaras no se doblan con huesos suaves, y la anchura de trazo se mantiene constante.
- No hay pesos manuales, ni cinemática inversa todavía.
- El recorte de un grupo no sigue a un hijo unido que se aleja del grupo.
- Rotar huesos con padres de escala no uniforme puede sesgarlos.

## Animación

- No hay papel cebolla ni tiradores de suavizado Bézier.
- Las claves se editan de una en una.
- Los degradados no se animan.
- La opacidad de un grupo multiplica cada elemento, así que las piezas superpuestas se transparentan entre sí durante un fundido.
- El panel Capas pone en gris los hijos de conmutación según el hijo guardado, no el animado.
- El sonido del lip-sync no se reproduce.

## Archivos

- La importación SVG omite el texto fluido, las imágenes, los filtros, los patrones, los marcadores y los guiones, y lo avisa.
- Un GIF no tiene transparencia suave.
- La exportación a Unity crea sprites cortados, pero todavía ningún AnimationClip.

## Edición

- No hay tiradores de sesgo; usa [Transformar](panel-transform.md).
- Unir solo funciona con dos nodos finales del mismo trazado.
- La pintura del trazo se edita como color plano en el panel.
- Pegar desplaza la copia en lugar de pegar en el cursor.
