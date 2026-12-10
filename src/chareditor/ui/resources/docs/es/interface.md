# La interfaz

## Las partes de la ventana

- **Menús**, arriba del todo: consulta [Menús](menus.md).
- **Barra de comandos**, debajo: los comandos más comunes como botones.
- **Barra de controles de herramienta**, debajo de la anterior: las opciones de la herramienta actual. Cambia con la herramienta.
- **Caja de herramientas**, a la izquierda: todas las [herramientas](tool-select.md).
- **Lienzo**, en el centro: la página, sobre un damero que representa la transparencia.
- **Paneles acoplados**, a la derecha, en pestañas.
- **Paleta**, bajo el lienzo: haz clic en un color para definir el relleno de la selección, y Shift+clic para su trazo. La muestra tachada significa ninguno. Con una parada de degradado seleccionada, colorea la parada.
- **Línea de tiempo**, abajo: consulta [Línea de tiempo](panel-timeline.md).
- **Barra de estado**, abajo del todo: el relleno y el trazo de la selección, la capa actual, los mensajes, la posición del cursor y un campo de zoom editable.

Muestra u oculta las barras desde Ver ▸ Mostrar/Ocultar.

## Moverse por el lienzo

| Acción | Cómo |
|---|---|
| Desplazar la vista | Arrastrar con el botón central, o Espacio + arrastrar |
| Acercar o alejar | Rueda del ratón, o `+` y `-` |
| Zoom a la selección, al dibujo, a la página | `3`, `4`, `5` |
| Zoom 1:1, centrar la página | `1`, `Ctrl+4` |

## La barra espaciadora y las flechas

**Espacio** reproduce o pausa la animación. Mantenlo pulsado y arrastra sobre el lienzo para desplazar la vista: soltarlo después de arrastrar no reproduce.

**Izquierda** y **Derecha** van al fotograma clave anterior y siguiente, y **Ctrl+Izquierda** y **Ctrl+Derecha** al fotograma anterior y siguiente. Pero lo que estás haciendo tiene prioridad:

- Con el [Selector](tool-select.md) y objetos seleccionados, las flechas solas los mueven. Deselecciona con `Esc` para usar las flechas en la línea de tiempo.
- Con una [herramienta de malla](tool-mesh.md) y puntos seleccionados, las flechas solas los desplazan.
- Mientras escribes un [texto](tool-text.md), mueven el cursor, y Espacio escribe un espacio.
- En un campo numérico o de texto editan ese campo; pulsa Intro o haz clic en el lienzo para terminar.
- Durante un arrastre, o mientras `G`, `R`, `S` o `E` actúan sobre un hueso, no hacen nada, para que el fotograma no cambie a mitad.

## Modificadores al arrastrar

- **Shift** mantiene las proporciones (formas, tiradores de escala) o ajusta los ángulos a 15° (rotación, polígonos, la pluma).
- **Ctrl** dibuja las formas desde su centro y limita los movimientos a un eje.

## El menú del clic derecho

Haz clic derecho en un objeto: se selecciona, salvo que ya forme parte de la selección, y un menú ofrece Cortar, Copiar, Pegar, Pegar en el sitio, Duplicar, Eliminar, Agrupar, Desagrupar, el orden en la pila, Voltear, Rotar, Exportar…, Trazado y Recorte y máscara, además de la unión cuando el documento tiene un esqueleto. Haz clic derecho en el lienzo vacío para obtener el menú de lo seleccionado, o Pegar y Seleccionar todo cuando no hay nada.

Funciona con la mayoría de las herramientas, pero no mientras escribes un texto o dibujas con la pluma. La herramienta Zoom aleja en su lugar, y las herramientas Hueso y Pose muestran el menú del hueso pulsado.

## Paneles

Cierra un panel con la × de su pestaña, o desde su barra de título cuando está solo o flotante, y vuelve a abrirlo desde su menú. Arrastra el separador entre paneles para cambiar su tamaño, también para hacer la línea de tiempo más alta o más baja. Arrastra una pestaña para llevar un panel a otro sitio. La aplicación recuerda qué paneles están abiertos y sus tamaños.

## Ajuste

Actívalo y desactívalo con el botón del imán a la derecha de la barra de controles de herramienta, o con `%`. La flecha junto al botón, y Ver ▸ Ajuste, eligen a qué ajustarse: Cuadrícula, Nodos, Bordes de objetos, Cajas contenedoras y Página.

Mover, escalar, dibujar formas, los clics de la pluma y arrastrar nodos o tiradores se ajustan. Los puntos ganan a los bordes, una marca naranja muestra el objetivo y la cuadrícula solo cuenta mientras se muestra. La distancia se define en [Preferencias](panel-preferences.md).

## Deshacer

Casi todo se puede deshacer con `Ctrl+Z` y rehacer con `Ctrl+Shift+Z` o `Ctrl+Y`. Un arrastre entero es un paso, y también lo son varias pulsaciones seguidas de las flechas.
