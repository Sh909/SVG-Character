# Trazados y booleanas

Todo lo del menú Trazado actúa sobre los objetos seleccionados.

## Convertir

- **Objeto a trazado:** convierte formas en trazados, y textos en los contornos de sus letras.
- **Trazo a trazado:** convierte un trazo en una forma rellena. Un objeto con relleno y trazo pasa a ser un grupo de dos trazados.

## Booleanas

**Unión, Diferencia, Intersección** y **Exclusión** conservan el estilo del objeto inferior.

- **División** corta los objetos de abajo en piezas rellenas siguiendo el superior.
- **Cortar trazado** divide sus contornos en piezas abiertas sin relleno.

Ambas eliminan el objeto superior.

## Otras

- **Combinar** reúne objetos en un solo trazado, con el estilo del objeto superior.
- **Separar** pone cada subtrazado en su propio trazado.
- **Simplificar** quita nodos y conserva las esquinas marcadas. Su tolerancia está en [Preferencias](panel-preferences.md).
- **Invertir** invierte la dirección del trazado.

Para dar forma a los nodos a mano, consulta la [herramienta Nodo](tool-node.md), y para construir formas a partir de sus piezas, el [Constructor de formas](tool-shape-builder.md).
