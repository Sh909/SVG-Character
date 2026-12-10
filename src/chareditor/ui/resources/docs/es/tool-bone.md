# Hueso

Atajo: `J`.

Construye esqueletos. Consulta [Esqueletos y unión](guide-skeleton.md) para ver cómo funcionan con el dibujo.

## Con el ratón

- **Arrastra** para crear un hueso. Desde la punta de un hueso crea un hijo conectado; en otro lugar, un hijo del hueso seleccionado o, sin hueso seleccionado, el primer hueso de un esqueleto nuevo.
- **Arrastra un hueso** para moverlo, y **Alt+arrastra su punta** para cambiar su dirección y longitud. Shift ajusta a 15°, y los huesos se ajustan a los pivotes.
- Un hueso que no empieza en la punta de su padre muestra una línea discontinua hasta esa punta, como en Blender, para que veas de qué cuelga.

## Teclas

Con un hueso seleccionado:

| Tecla | Qué hace |
|---|---|
| `G` | Mueve el hueso con el puntero. Con el ajuste activado, su cabeza se pega a la cola de otro hueso, y hacer clic ahí lo convierte en hijo conectado de ese hueso. |
| `R` | Pregunta si rotar alrededor de la cabeza o de la cola, y luego lo gira con el puntero. Shift ajusta a 15°. |
| `S` | Cambia su longitud. |
| `E` | Extruye un hueso nuevo desde su punta. |
| `Shift+D` | Lo duplica con sus hijos. |
| `Alt+F` | Hace que apunte en sentido contrario. |
| `Delete` | Lo elimina con sus hijos. |

Mientras actúan `G`, `R`, `S` o `E`, escribe un valor (distancia, grados, factor o longitud) y pulsa `X` o `Y` para bloquear un eje; `Backspace` corrige. Clic o `Enter` confirma; `Esc` o clic derecho cancela. Cada uno es un paso de deshacer.

## El menú del clic derecho

Haz clic derecho en un hueso:

- **Quitar padre:** pasa a ser un hueso raíz y se queda donde está.
- **Conectar al padre:** mueve su cabeza a la cola del padre.
- **Definir padre:** cualquier hueso del esqueleto que no sea hijo suyo; se queda donde está.
- **Mover (G), Rotar (R), Longitud (S), Extruir (E), Duplicar (Shift+D)**.
- **Subdividir:** una cadena sobre la misma línea. El dibujo unido y las claves se quedan con la primera pieza.
- **Cambiar dirección (Alt+F)**.
- **Simetrizar (.L / .R):** refleja un hueso llamado `.L` o `.R`, y sus hijos, respecto al primer hueso raíz. Vuelve a ejecutarlo después de editar un lado.
- **Renombrar…** y **Eliminar hueso**.
