# Generar movimiento

Animación ▸ Generar movimiento… pone claves de un movimiento en los objetos seleccionados o en el hueso seleccionado, de modo que no hay que calcular ningún punto a mano. Elige antes una animación en la [Línea de tiempo](panel-timeline.md). Es un solo paso de deshacer.

Un objeto sin malla recibe una de 16 puntos en su contorno. Para controlar los puntos, crea antes la [malla](tool-mesh.md).

## Los movimientos

| Movimiento | Qué hace | En un hueso |
|---|---|---|
| Onda | Las crestas recorren el objeto, como en una bandera. | No disponible |
| Flotar | Todo se mueve junto. | Mueve el hueso |
| Pulso | Crece y se encoge desde su centro, como al respirar. | Escala el hueso |
| Balanceo | Un lado se queda quieto y el otro oscila, curvándose como la hierba. | Rota el hueso |

## Las opciones

- **Cantidad:** cuánto, en unidades de la página. En un hueso, un Balanceo va en grados y un Pulso en porcentaje.
- **Ciclos:** cuántas veces se repite en los fotogramas elegidos.
- **Ondas:** cuántas ondas caben a lo ancho del objeto.
- **Dirección:** hacia dónde se mueve en la página; 0 es la derecha y 90 abajo. El lado quieto está un cuarto de vuelta en sentido horario desde ella: al moverse hacia abajo es la izquierda, hacia la derecha la parte inferior, hacia la izquierda la parte superior, y hacia arriba la derecha.
- **Un lado se queda quieto:** la onda crece desde ese lado, como una bandera en su mástil.
- **Primer fotograma, Último fotograma:** el tramo que rellenar. Las claves que ya haya se sustituyen.
- **Clave cada:** con qué frecuencia poner una clave. Menos claves son más fáciles de editar, y los fotogramas intermedios se interpolan.
- **Añadir a las claves que ya hay:** lo superpone, para que algo pueda flotar y ondear a la vez.

## Bucles

Cada movimiento vuelve a donde empezó. Sobre una animación en bucle completa activa **Cerrar** en la Línea de tiempo, de modo que se repite sin saltos, por muy separadas que estén las claves.
