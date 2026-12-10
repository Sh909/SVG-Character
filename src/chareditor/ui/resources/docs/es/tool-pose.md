# Pose

Atajo: `O`.

Posa los huesos, en modo pose. Posar nunca cambia el dibujo.

## Con el ratón

- **Arrastra un hueso** para rotarlo: sus hijos y el dibujo unido lo siguen. Shift ajusta a 15°.
- **Arrastra el origen de un hueso raíz** para mover el esqueleto.
- **Haz clic en una pieza unida** para seleccionar su hueso.
- El hueso seleccionado muestra una flecha curva de rotación pasada su punta y, en un hueso raíz, una flecha de movimiento en cuatro direcciones en su origen. Ambas se pueden arrastrar.

## Teclas

Con un hueso seleccionado:

| Tecla | Qué hace |
|---|---|
| `G`, `R`, `S` | Lo mueven, rotan y escalan con el puntero. Escribe un valor, y `X` o `Y` bloquean un eje. |
| `Alt+G`, `Alt+R`, `Alt+S` | Borran su movimiento, rotación y escala. |
| `Ctrl+C` | Copia la pose del esqueleto. |
| `Ctrl+V` | Pega la pose. |
| `Ctrl+Shift+V` | La pega reflejada: los huesos `.L` y `.R` se intercambian. |
| `Space` | Reproduce o pausa la animación, como con todas las herramientas. |
| `Left`, `Right` | Van al fotograma clave anterior y siguiente. |
| `Ctrl+Left`, `Ctrl+Right` | Van al fotograma anterior y siguiente. |

Todo ello pone claves al animar, y el clic derecho en un hueso ofrece los mismos comandos.
