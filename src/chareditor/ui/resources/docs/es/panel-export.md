# Exportar

Ábrelo con `Ctrl+Shift+E` para la pestaña Imagen, o `Ctrl+Shift+X` para la pestaña Animación. Exportar… en el menú del clic derecho también lo abre. Exporta lo que el documento muestra: la pose, el fotograma y las mallas.

## El área

Como en Inkscape, los botones eligen qué exportar:

- **Página**.
- **Dibujo:** todo lo que se ve.
- **Selección:** los objetos seleccionados. No se puede elegir sin nada seleccionado, y al abrir el panel con objetos seleccionados empieza en ella.
- **Personalizada:** los números **X, Y, W, H**. Escribir un número cambia a ella.

**Solo los objetos seleccionados** oculta todo lo demás, también dentro de un área mayor.

## Pestaña Imagen

- **Escala:** píxeles por unidad del documento. **Tamaño** muestra el resultado en píxeles.
- **Formato:** PNG, WebP (sin pérdida) o SVG (vectorial).
- **Fondo:** Transparente, Blanco, Negro o Personalizado…. Un SVG no tiene.
- **Archivo**, **Examinar…** y **Exportar**.

## Pestaña Animación

Marca una o varias animaciones; la activa empieza marcada.

- **Primer fotograma, Último fotograma:** el intervalo.
- **Imágenes:** cuántas tomar del intervalo, repartidas por igual; Todas toma cada fotograma. La línea de debajo enumera los fotogramas y la velocidad. Los archivos animados y las hojas se reproducen a la velocidad que conserva la duración. Una animación en bucle deja fuera el final del intervalo, para que el bucle no dé un tirón; una que se reproduce una vez conserva su primer y último fotograma.
- El **área**. En una animación, Dibujo y Selección abarcan el dibujo en todos los fotogramas, para que no salte; solo Personalizada muestra números.
- **Formato:** consulta más abajo.
- **Escala**.
- **Margen interior:** píxeles transparentes alrededor del dibujo, cuando el área se ajusta.
- **Separación, Columnas:** el hueco entre las celdas de una hoja, y cuántas a lo ancho. Auto la hace más o menos cuadrada.
- **Fondo**.
- **Carpeta, Nombre de archivo** y **Exportar**.

## Formatos

| Formato | Qué escribe |
|---|---|
| GIF (256 colores) | Un archivo animado por animación. No tiene transparencia suave, así que elige un fondo para bordes limpios. |
| APNG (alfa completo) | Un archivo animado, con color y transparencia completos. Se guarda como `.png`, que abre cualquier visor: un APNG es un PNG que se anima. Una hoja exportada en la misma carpeta lleva el mismo nombre, así que usa una carpeta para cada uno. |
| WebP (archivo pequeño) | Un archivo animado, sin pérdida, con color y transparencia completos. |
| Fotogramas PNG | Un PNG por imagen. |
| Fotogramas SVG | Un archivo vectorial por imagen. |
| Hoja + Godot | Una hoja de sprites por animación y un `.tres`, un recurso SpriteFrames de Godot 4 con cada animación, sus fps y su bucle. Mantén los PNG a su lado, y úsalo en un AnimatedSprite2D. |
| Hoja + Unity | Una hoja de sprites por animación con su `.png.meta`, importada como Sprite (Multiple) y ya cortada, con el pivote en el centro. Selecciona los sprites y arrástralos a la escena para crear un clip. |
| Hoja + JSON | Una hoja de sprites con datos «JSON Hash» de TexturePacker, que leen Phaser y la mayoría de los importadores de motores. |

Los nombres de archivo y las carpetas siguen al proyecto hasta que los cambies. El resultado, o por qué falló, se muestra al pie de la pestaña.
