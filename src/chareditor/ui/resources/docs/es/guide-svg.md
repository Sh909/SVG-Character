# Archivos SVG

## Abrir e importar

- **Archivo ▸ Abrir…** abre un `.svg` como documento nuevo sin guardar.
- **Archivo ▸ Importar…** añade un grupo por cada capa del SVG a la capa actual.

El texto fluido, el texto sobre trazado, las imágenes, los filtros, los patrones, los marcadores y los guiones no son compatibles: se omiten y se enumeran en un aviso. Un texto con varios estilos toma el primero.

## Exportar

El panel [Exportar](panel-export.md) escribe SVG estándar, con capas y tipos de nodo de Inkscape, así que puede ir y venir con Inkscape. Escribe lo que ves, posado en modo pose. Los textos son elementos `<text>`, o contornos si «Exportar texto como trazados» está activado en [Preferencias](panel-preferences.md).

## Degradados doblados

Ningún degradado SVG puede seguir una curva. Por eso, un degradado que una [malla](tool-mesh.md) dobla se escribe como bandas planas finas dentro de un recorte, unos 80 KB por forma, que pueden notarse un poco con mucho zoom. Un degradado que la malla deja en reposo sigue siendo un degradado real.
