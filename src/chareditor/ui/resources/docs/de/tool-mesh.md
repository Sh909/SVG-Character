# Netzverformung und Konturnetz

Beide biegen ein Objekt oder eine Gruppe mit Punkten, die du ziehst. Die Zeichnung fließt weich durch sie hindurch, und die Kontur folgt dem Rand mit ihrer üblichen Breite. Verläufe biegen sich mit der Form, auch über alle Objekte einer Gruppe hinweg.

Die gezeichnete Grafik bleibt bis Anwenden unverändert, daher lässt sich eine Verformung immer ändern oder entfernen. Ein Objekt hat ein Netz, einer Art: Entferne es, um das andere Werkzeug zu nutzen.

Wohin eine Netzänderung geht, hängt vom Modus ab:

- **Im Posenmodus mit einer Animation** setzt eine Bewegung einen Schlüssel auf das Netz im aktuellen Bild, es wird also animiert.
- **Andernfalls** bleibt die Verformung bestehen.

Ein Stück mit Netz lässt sich auch an einen Knochen binden: Das Netz formt es, und der Knochen trägt es. Um es zu bewegen, ohne Punkte auszurechnen, siehe [Bewegung erzeugen](guide-motion.md).

## Netzverformung

Tastenkürzel: `Shift+M`.

Ein Raster über dem Objekt, für großflächige Verformungen wie eine Fahne oder ein Stauchen.

Klicke auf ein Objekt oder eine Gruppe, um ein Raster darüberzulegen, und ziehe seine Punkte.

Werkzeugsteuerung:

- **Zeilen** und **Spalten:** die Größe des Rasters. Beim Ändern bleibt die Verformung so nah, wie es das neue Raster erlaubt.
- **Zurücksetzen:** bringt jeden Punkt in die Ruhelage zurück.
- **Anwenden:** arbeitet die Verformung in die Zeichnung ein, deren Formen zu Pfaden werden. Das Netz und seine Schlüssel verschwinden.
- **Entfernen:** nimmt das Netz weg; die Zeichnung wird wieder, wie sie gezeichnet wurde.

## Konturnetz

Tastenkürzel: `Shift+K`.

Punkte, die du setzt, um dem Umriss einer Figur zu folgen.

Klicke auf ein Objekt oder eine Gruppe, dann klicke, um Punkte zu setzen. In der Nähe des Umrisses rasten sie dort ein, und eine Vorschau zeigt wo; im Objekt bleiben sie, wo du klickst. Die Form verläuft genau durch jeden Punkt, und ein neuer Punkt ändert die Form nicht, in keinem Bild.

Werkzeugsteuerung:

- **Punkte** und **Auto:** setzt so viele Punkte entlang der Kontur, Ecken zuerst, anstelle der vorhandenen. Bei einer Gruppe verlaufen sie um den vereinten Umriss ihrer Formen.
- **Zurücksetzen, Anwenden** und **Entfernen,** wie oben.

## Tasten, bei beiden

| Taste | Was sie tut |
|---|---|
| Shift+Klick, oder drumherum ziehen | Wählt mehrere Punkte aus. |
| `Ctrl+A` | Wählt alle Punkte aus. |
| Pfeiltasten | Verschieben die ausgewählten Punkte. Ohne Auswahl gehen `Left` und `Right` zu den Schlüsselbildern. |
| `Ctrl+Left`, `Ctrl+Right` | Gehen durch die Bilder. |
| `Delete` | Netzverformung bringt sie in die Ruhelage zurück; Konturnetz entfernt sie. |
| `Esc` | Hebt die Auswahl der Punkte auf, dann die des Objekts. |

## Gut zu wissen

- **Anwenden lehnt einen gebogenen Verlauf ab,** weil ein Pfad ihn nicht enthalten kann. Behalte das Netz: Es wird wie gezeigt dargestellt und exportiert.
- **Beschneidungen und Masken biegen sich nicht.**
- **Umkehren, Vereinfachen und Zerlegen verwerfen das Netz,** wende es also vorher an.
- In SVG wird ein gebogener Verlauf als dünne, einfarbige Bänder geschrieben. Siehe [SVG-Dateien](guide-svg.md).
