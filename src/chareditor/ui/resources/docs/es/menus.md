# Menús

Cada entrada de cada menú. Los paneles que abre un menú tienen su propia página.

## Archivo

| Entrada | Atajo | Qué hace |
|---|---|---|
| Nuevo | `Ctrl+N` | Empieza un proyecto vacío. |
| Abrir… | `Ctrl+O` | Abre un proyecto `.chrproj`, o un `.svg` como documento nuevo sin guardar. |
| Guardar | `Ctrl+S` | Guarda el proyecto. |
| Guardar como… | `Ctrl+Shift+S` | Guarda el proyecto con otro nombre. |
| Importar… | `Ctrl+I` | Añade un SVG a este documento, con un grupo por cada capa del SVG. Consulta [Archivos SVG](guide-svg.md). |
| Exportar… | `Ctrl+Shift+E` | Abre el panel [Exportar](panel-export.md) en su pestaña Imagen. |
| Exportar animación… | `Ctrl+Shift+X` | Abre el panel Exportar en su pestaña Animación. |
| Propiedades del documento… | `Ctrl+Shift+D` | Abre [Propiedades del documento](panel-document.md). |
| Salir | `Ctrl+Q` | Cierra la aplicación, preguntando antes por los cambios sin guardar. |

## Editar

| Entrada | Atajo | Qué hace |
|---|---|---|
| Deshacer | `Ctrl+Z` | Deshace el último paso. |
| Rehacer | `Ctrl+Shift+Z` | Lo rehace (`Ctrl+Y` también funciona). |
| Cortar | `Ctrl+X` | Copia la selección y la elimina. |
| Copiar | `Ctrl+C` | Copia la selección. |
| Pegar | `Ctrl+V` | Pega, un poco apartado del original. |
| Pegar en el sitio | `Ctrl+Alt+V` | Pega donde estaba el original. |
| Duplicar | `Ctrl+D` | Copia la selección justo encima de sí misma. |
| Eliminar | `Del` | Elimina la selección (`Backspace` también funciona). |
| Seleccionar todo | `Ctrl+A` | Selecciona todos los objetos que no estén ocultos ni bloqueados, en todas las capas. |
| Deseleccionar | | No selecciona nada (`Esc` con el Selector). |
| Ajustar página a la selección | `Ctrl+Shift+R` | Ajusta la página a la selección, o al dibujo si no hay nada seleccionado. |
| Preferencias… | `Ctrl+Shift+P` | Abre [Preferencias](panel-preferences.md). |
| Permitir conexión de IA | | Deja que una IA edite el documento abierto. Consulta [IA y línea de comandos](ai-and-cli.md). |

## Ver

| Entrada | Atajo | Qué hace |
|---|---|---|
| Zoom ▸ Acercar | `+` | Acerca la vista. |
| Zoom ▸ Alejar | `-` | Aleja la vista. |
| Zoom ▸ Zoom 1:1 | `1` | Una unidad del documento es un píxel de pantalla. |
| Zoom ▸ Zoom a la selección | `3` | Encaja la selección en la vista. |
| Zoom ▸ Zoom al dibujo | `4` | Encaja todo el dibujo en la vista. |
| Zoom ▸ Zoom a la página | `5` | Encaja la página en la vista. |
| Zoom ▸ Centrar página | `Ctrl+4` | Centra la página sin cambiar el zoom. |
| Mostrar/Ocultar ▸ Barra de comandos | | Muestra u oculta la barra de comandos. |
| Mostrar/Ocultar ▸ Barra de controles de herramienta | | Muestra u oculta las opciones de la herramienta. |
| Mostrar/Ocultar ▸ Caja de herramientas | | Muestra u oculta las herramientas. |
| Mostrar/Ocultar ▸ Reglas | `Ctrl+R` | Muestra u oculta las reglas. |
| Mostrar/Ocultar ▸ Paleta | | Muestra u oculta los colores. |
| Mostrar/Ocultar ▸ Barra de estado | | Muestra u oculta la barra de estado. |
| Cuadrícula de página | `#` | Muestra u oculta la cuadrícula. |
| Ajuste ▸ Activar ajuste | `%` | Activa y desactiva el [ajuste](interface.md). |
| Ajuste ▸ Cuadrícula | | Se ajusta a la cuadrícula, mientras se muestra. |
| Ajuste ▸ Nodos | | Se ajusta a los nodos de los trazados. |
| Ajuste ▸ Bordes de objetos | | Se ajusta a los contornos. |
| Ajuste ▸ Cajas contenedoras | | Se ajusta a esquinas, puntos medios y centros de las cajas. |
| Ajuste ▸ Página | | Se ajusta a la página. |

## Capa

| Entrada | Atajo | Qué hace |
|---|---|---|
| Capas y objetos… | `Ctrl+Shift+L` | Abre [Capas y objetos](panel-layers.md). |
| Añadir capa | `Ctrl+Shift+N` | Añade una capa. |
| Renombrar capa… | | Renombra la capa actual. |
| Duplicar capa actual | | Copia la capa actual con lo que contiene. |

## Objeto

| Entrada | Atajo | Qué hace |
|---|---|---|
| Capas y objetos… | `Ctrl+Shift+L` | Abre ese panel. |
| Relleno y trazo… | `Ctrl+Shift+F` | Abre [Relleno y trazo](panel-fill-stroke.md). |
| Texto y fuente… | `Ctrl+Shift+T` | Abre [Texto y fuente](panel-text.md). |
| Transformar… | `Ctrl+Shift+M` | Abre [Transformar](panel-transform.md). |
| Alinear y distribuir… | `Ctrl+Shift+A` | Abre [Alinear y distribuir](panel-align.md). |
| Agrupar | `Ctrl+G` | Pone los objetos seleccionados en un grupo. |
| Desagrupar | `Ctrl+Shift+G` | Disuelve los grupos seleccionados (`Ctrl+U` también funciona). |
| Grupo de conmutación | | Hace que un grupo muestre un hijo cada vez. Consulta [Cambio de sprites](guide-swaps.md). |
| Hijo siguiente de conmutación | `Alt+.` | Muestra el hijo siguiente. |
| Hijo anterior de conmutación | `Alt+,` | Muestra el hijo anterior. |
| Recorte ▸ Definir recorte | | Muestra solo lo que hay dentro del objeto superior. Consulta [Recorte y máscara](guide-clip-mask.md). |
| Recorte ▸ Liberar recorte | | Devuelve el recorte al dibujo. |
| Máscara ▸ Definir máscara | | Usa el brillo del objeto superior como opacidad. |
| Máscara ▸ Liberar máscara | | Devuelve la máscara al dibujo. |
| Subir a la cima | `Home` | Lleva la selección por encima de todo en su capa. |
| Subir | `PgUp` | La sube un paso. |
| Bajar | `PgDown` | La baja un paso. |
| Bajar al fondo | `End` | La lleva por debajo de todo en su capa. |
| Rotar 90° horario | `Ctrl+]` | La gira en sentido horario. |
| Rotar 90° antihorario | `Ctrl+[` | La gira en sentido antihorario. |
| Voltear en horizontal | `H` | La refleja de izquierda a derecha. |
| Voltear en vertical | `V` | La refleja de arriba abajo. |

## Trazado

Todo esto se explica en [Trazados y booleanas](guide-paths.md).

| Entrada | Atajo | Qué hace |
|---|---|---|
| Objeto a trazado | `Ctrl+Shift+C` | Convierte formas y textos en trazados editables. |
| Trazo a trazado | `Ctrl+Alt+C` | Convierte un trazo en una forma rellena. |
| Unión | `Ctrl++` | Une los objetos en uno. |
| Diferencia | `Ctrl+-` | Recorta el objeto superior del que está debajo. |
| Intersección | `Ctrl+*` | Conserva lo que comparten. |
| Exclusión | `Ctrl+^` | Conserva lo que no comparten. |
| División | `Ctrl+/` | Corta los objetos de abajo en piezas rellenas siguiendo el superior. |
| Cortar trazado | `Ctrl+Alt+/` | Divide sus contornos siguiendo el superior. |
| Combinar | `Ctrl+K` | Reúne objetos en un solo trazado. |
| Separar | `Ctrl+Shift+K` | Pone cada subtrazado en su propio trazado. |
| Simplificar | `Ctrl+L` | Quita nodos, conservando las esquinas marcadas. |
| Invertir | | Invierte la dirección del trazado. |

## Texto

| Entrada | Atajo | Qué hace |
|---|---|---|
| Texto y fuente… | `Ctrl+Shift+T` | Abre [Texto y fuente](panel-text.md). |

## Esqueleto

| Entrada | Atajo | Qué hace |
|---|---|---|
| Modo pose | `Ctrl+Tab` | Pasa de editar a posar y viceversa. |
| Mostrar huesos | `Ctrl+Shift+H` | Muestra u oculta los huesos. |
| Unir al hueso | `Ctrl+P` | Hace que los objetos seleccionados sigan al hueso seleccionado. Consulta [Esqueletos y unión](guide-skeleton.md). |
| Unir suave al esqueleto | `Ctrl+Alt+P` | Hace que los huesos del esqueleto doblen una forma. |
| Desunir del hueso | | Libera los objetos seleccionados. |
| Restablecer pose de unión | | Devuelve los huesos al reposo. |
| Huesos… | `Ctrl+Shift+J` | Abre el panel [Huesos](panel-bones.md). |

## Animación

| Entrada | Atajo | Qué hace |
|---|---|---|
| Reproducir / Pausa | `Space` | Reproduce o pausa la animación. Mantenerlo pulsado y arrastrar sobre el lienzo desplaza la vista. |
| Fotograma anterior | `Ctrl+Left` | Retrocede un fotograma. |
| Fotograma siguiente | `Ctrl+Right` | Avanza un fotograma. |
| Insertar clave | `K` | Pone clave al hueso seleccionado y a los modificados. |
| Clave automática | | Pone clave a cada pose al hacerla. |
| Añadir fotograma clave | | Marca este fotograma como fotograma clave. Consulta [Animación](guide-animation.md). |
| Fotograma clave anterior | `Left` | Va al fotograma clave anterior. Consulta [La interfaz](interface.md) para saber cuándo una herramienta usa las flechas. |
| Fotograma clave siguiente | `Right` | Va al fotograma clave siguiente. |
| Bloquear fotograma clave pasado | | Conserva lo que muestra el fotograma clave anterior al poner claves después de él. |
| Bloquear fotograma clave futuro | | Conserva lo que muestra el fotograma clave siguiente al poner claves antes de él. |
| Generar movimiento… | | Pone claves de una onda, flotación, pulso o balanceo. Consulta [Generar movimiento](guide-motion.md). |
| Importar lip-sync… | | Pone claves a una boca desde un archivo de Papagayo o Rhubarb. Consulta [Cambio de sprites](guide-swaps.md). |
| Línea de tiempo… | `Ctrl+Alt+T` | Abre la [Línea de tiempo](panel-timeline.md). |

## Ayuda

| Entrada | Atajo | Qué hace |
|---|---|---|
| Documentación | | Abre esta ventana. |
| Acerca de | | Dice qué es el programa. |
