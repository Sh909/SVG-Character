# Cambio de sprites y lip-sync

## Claves de visibilidad

Selecciona objetos en [Capas y objetos](panel-layers.md), y pulsa **Mostrar** u **Ocultar** en la Línea de tiempo para cambiarlos desde el fotograma actual. Antes de la primera clave de visibilidad de un objeto, se ve como lo guarda el dibujo.

## Grupos de conmutación

La forma más fácil de cambiar sprites, como formas de boca, manos abiertas y cerradas u ojos.

1. Pon las variantes de la parte en un grupo.
2. Usa Objeto ▸ Grupo de conmutación, o haz clic derecho en él en el panel Capas. Entonces muestra solo un hijo; los demás aparecen en gris en el panel.
3. Elige el hijo mostrado con clic derecho ▸ Mostrar en la conmutación en el panel Capas, o con Objeto ▸ Hijo siguiente de conmutación (`Alt+.`) e Hijo anterior de conmutación (`Alt+,`), sobre el grupo o uno de sus hijos.

En modo pose con una animación, cada cambio pone clave en el fotograma actual, en una fila «⇄» de la Línea de tiempo; pasa el puntero sobre una clave para ver el hijo que muestra. Si no, cambia el hijo que el grupo muestra por defecto. Los huesos, los recortes y la exportación funcionan como con cualquier grupo.

## Lip-sync

Animación ▸ Importar lip-sync…:

1. Selecciona el grupo de conmutación de la boca.
2. Abre un archivo `.pgo` de Papagayo o un archivo de Rhubarb Lip Sync (`.tsv`, `.xml`, `.json`). Rhubarb crea uno automáticamente a partir de un `.wav`.
3. Una tabla muestra cada fonema con la boca que le corresponde, rellenada por nombre, sin distinguir mayúsculas; `rest`, `X` y `closed` cuentan como la misma forma. Cambia cualquiera, o elige «mantener la boca anterior».

Las claves empiezan en el fotograma elegido, el actual por defecto, y sustituyen las claves del grupo en ese tramo. La animación crece si hace falta. El sonido no se reproduce.
