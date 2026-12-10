# Skelette und Bindung

Ein Dokument kann mehrere unabhängige Skelette haben. Im **Bearbeitungsmodus** zeichnest du und baust sie mit dem [Werkzeug Knochen](tool-bone.md); im **Posenmodus** (`Ctrl+Tab`) posierst du sie mit dem [Werkzeug Pose](tool-pose.md). Das Posieren ändert nie die Zeichnung, und Skelett ▸ Bindepose zurücksetzen stellt alles wieder her.

## Starre Bindung

Für Teile, die sich nicht biegen, etwa einen Unterarm.

Wähle mit der Auswahl die Objekte oder Gruppen aus, Shift+Klick auf den Knochen, dann drücke `Ctrl+P` (Skelett ▸ An Knochen binden), oder nutze das Bedienfeld [Knochen](panel-bones.md). Vom Knochen lösen gibt sie frei.

Verschiebe zuerst das Drehzentrum auf das Gelenk: siehe die [Auswahl](tool-select.md).

## Weiche Bindung

Für eine durchgehende Form, etwa einen ganzen Arm oder einen Schwanz.

Wähle die Form aus und drücke `Ctrl+Alt+P` (Skelett ▸ Weich an Skelett binden). Alle Knochen des Skeletts des ausgewählten Knochens, oder des einzigen, biegen sie. Die Gewichte sind automatisch, nach dem Abstand zu den Knochen in Ruhelage, sodass das Bearbeiten der Zeichnung sie nie verdirbt und keine zusätzlichen Knoten nötig sind.

## Gut zu wissen

- Posen und Schlüssel werden relativ zur Ruhepose gespeichert, daher überträgt sich das Bewegen oder Ausrichten eines Knochens im Bearbeitungsmodus nach dem Animieren auf jeden Schlüssel.
- Das Aufheben der Gruppierung einer an einen Knochen gebundenen Gruppe bindet stattdessen jedes ihrer Kinder.
- Der SVG-Export schreibt, was du siehst, im Posenmodus posiert. Das Skelett selbst wird im `.chrproj`-Projekt gespeichert.
- Von älteren Versionen gespeicherte Projekte werden beim Öffnen konvertiert und sehen gleich aus. Einmal neu gespeichert, öffnen sie sich in diesen älteren Versionen nicht mehr.
