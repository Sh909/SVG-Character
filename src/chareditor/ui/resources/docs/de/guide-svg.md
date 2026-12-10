# SVG-Dateien

## Öffnen und importieren

- **Datei ▸ Öffnen…** öffnet ein `.svg` als neues, ungespeichertes Dokument.
- **Datei ▸ Importieren…** fügt der aktuellen Ebene eine Gruppe je SVG-Ebene hinzu.

Fließtext, Text auf Pfad, Bilder, Filter, Muster, Marker und Strichelungen werden nicht unterstützt: Sie werden übersprungen und in einer Warnung aufgeführt. Ein Text mit mehreren Stilen nimmt den ersten.

## Exportieren

Das Bedienfeld [Exportieren](panel-export.md) schreibt Standard-SVG, mit Inkscape-Ebenen und Knotentypen, sodass es mit Inkscape hin und her gehen kann. Es schreibt, was du siehst, im Posenmodus posiert. Texte sind `<text>`-Elemente, oder Umrisse, wenn „Text als Pfade exportieren“ in den [Einstellungen](panel-preferences.md) eingeschaltet ist.

## Gebogene Verläufe

Kein SVG-Verlauf kann einer Kurve folgen. Daher wird ein von einem [Netz](tool-mesh.md) gebogener Verlauf als dünne, einfarbige Bänder innerhalb einer Beschneidung geschrieben, etwa 80 KB je Form, was bei starkem Vergrößern etwas sichtbar sein kann. Ein Verlauf, den das Netz in Ruhe lässt, bleibt ein echter Verlauf.
