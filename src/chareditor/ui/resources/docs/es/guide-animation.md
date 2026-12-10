# Animación

Las animaciones pertenecen al documento, así que una animación puede mover varios esqueletos, como un personaje y su arma. Créalas en la [Línea de tiempo](panel-timeline.md).

## Claves

Con **Clave automática** activada, como viene por defecto, posar un hueso le pone clave en el fotograma actual. Desactivada, los cambios quedan pendientes hasta Insertar clave (`K`), que pone clave al hueso seleccionado y a los modificados; ir a otro fotograma descarta lo que no tenía clave.

Entre claves, la pose se interpola. Antes de la primera clave y después de la última se mantiene la más cercana. Para un bucle que no necesite una clave para volver, activa **Cerrar** en la Línea de tiempo.

## Interpolación

Haz clic derecho en una clave para elegir cómo continúa hasta la siguiente:

- **Suave (limitado):** el valor por defecto. Una curva suave por las claves que nunca las sobrepasa, así que no rebota.
- **Suave (TCB):** una curva suave moldeada por la tensión, la continuidad y el sesgo de la clave, de -1 a 1, en Ajustes TCB…. Con todo a 0 puede pasarse un poco de un pico.
- **Lineal, Suavizado entrada-salida** o **Paso (mantener)**.

## Qué se puede animar

- **Huesos,** con la herramienta Pose.
- **Mallas,** con las [herramientas de malla](tool-mesh.md): un movimiento pone clave en el fotograma actual.
- **Opacidad y colores planos,** para destellos de daño, fundidos y cambios de color: en modo pose con una animación, cambiar la opacidad, un relleno plano o un trazo plano de los objetos seleccionados pone clave en el fotograma actual, en lugar de cambiar el dibujo. Vale para el panel, la paleta y el cuentagotas. La opacidad de un grupo multiplica la de todo lo que contiene. Los degradados y la ausencia de pintura no se animan: esos cambios siguen editando el dibujo, igual que la anchura de trazo.
- **Visibilidad y cambio de sprites:** consulta [Cambio de sprites y lip-sync](guide-swaps.md).

Para que el movimiento se calcule solo, consulta [Generar movimiento](guide-motion.md).

## Fotogramas clave

Marcas con nombre para las poses principales de una animación, como contacto y paso, igual que en Synfig. Se ven como triángulos en la regla. Añade uno con **+ Fotograma clave**, o con clic derecho en la regla. Un fotograma clave no añade claves por sí mismo. `Left` y `Right` saltan entre ellos.

- **Arrastra un fotograma clave para reajustar el tiempo:** las claves de su fotograma se mueven con él, las claves entre él y los fotogramas clave vecinos se estiran o comprimen en el tiempo, desde el fotograma 0 si no hay ninguno antes, y después del último fotograma clave se desplazan con él. Las claves comprimidas en un mismo fotograma se quedan en una. Los fotogramas clave inactivos, en gris, se mueven solos.
- **Duplicar en el fotograma…** pone clave a todas las pistas en otro fotograma con lo que muestra el fotograma clave.
- **Bloqueo ◀ y Bloqueo ▶,** activados por defecto y recordados: poner una clave entre dos fotogramas clave pone antes una clave a la pista en el fotograma clave anterior o siguiente con lo que mostraba ahí, para que las poses de los fotogramas clave no cambien.

## Reproducir

Usa el botón Reproducir o `Space`. `Ctrl+Left` y `Ctrl+Right` recorren los fotogramas.
