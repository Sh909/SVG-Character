# Línea de tiempo

Ábrela con `Ctrl+Alt+T`. Está en la parte inferior de la ventana; arrastra su borde superior para cambiar su altura. Consulta [Animación](guide-animation.md) para ver cómo funcionan las claves.

## Primera fila: la animación

- La lista elige la animación, lo que entra en el modo pose. **(ninguna: pose libre)** vuelve a la pose libre de cada esqueleto.
- **Nueva, Duplicar, Renombrar, Eliminar**.
- **fps:** fotogramas por segundo.
- **fotogramas:** cuánto dura.
- **Bucle:** vuelve a empezar al final.
- **Cerrar:** las últimas claves de cada pista continúan hacia las primeras, así que un bucle no necesita una clave para volver, y la curva pasa suave por la unión.

## Segunda fila: reproducir y poner claves

- Los botones de fotograma primero, anterior, siguiente y último, **Reproducir** (`Space`) y **Fotograma**. `Ctrl+Left` y `Ctrl+Right` recorren los fotogramas, y `Left` y `Right` los fotogramas clave.
- **Mostrar huesos:** oculta los huesos en el lienzo para ver al personaje, o lo que se anime, sin ellos (`Ctrl+Shift+H`).
- **Clave automática:** posar un hueso pone clave en el fotograma actual. Desactivada, los cambios quedan pendientes hasta **Clave (K)**, e ir a otro fotograma los descarta.
- **Mostrar, Ocultar:** ponen clave de visible u oculto a los objetos seleccionados desde este fotograma.
- **+ Fotograma clave:** marca este fotograma como fotograma clave.
- **Bloqueo ◀, Bloqueo ▶:** poner una clave entre dos fotogramas clave pone antes una clave a la pista en el fotograma clave anterior o siguiente con lo que mostraba ahí, para que las poses de los fotogramas clave no cambien.

## Las filas

Cada hueso o propiedad animados tiene una fila. Una fila «⇄» es un grupo de conmutación, una «◐» una propiedad animada y una «▦» una malla.

- **Haz clic en un fotograma** para ir a él, y arrastra para recorrerlos.
- **Arrastra una clave** para moverla. `Delete` quita la clave seleccionada.
- **Las claves muestran cómo continúan:** los rombos son lineales, los cuadrados redondeados suaves (con un punto: TCB), los círculos suavizado y los cuadrados paso.
- **Haz clic derecho en una clave** para elegir su interpolación, con Ajustes TCB… para tensión, continuidad y sesgo, o Eliminar clave.

## La regla

Los fotogramas clave son triángulos en la regla, con una línea discontinua a través de las filas.

- **Doble clic en uno** para renombrarlo.
- **Arrastra uno** para reajustar el tiempo: consulta [Animación](guide-animation.md).
- **Haz clic derecho en la regla** para añadir uno, y clic derecho en uno para Renombrar…, Activo, Duplicar en el fotograma…, Eliminar fotograma clave y Eliminar fotograma clave y sus claves.
