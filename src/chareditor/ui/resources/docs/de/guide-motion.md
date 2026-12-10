# Bewegung erzeugen

Animation ▸ Bewegung erzeugen… setzt Schlüssel für eine Bewegung auf die ausgewählten Objekte oder den ausgewählten Knochen, sodass kein Punkt von Hand berechnet werden muss. Wähle zuerst eine Animation in der [Zeitleiste](panel-timeline.md). Es ist ein Rückgängig-Schritt.

Ein Objekt ohne Netz bekommt eines mit 16 Punkten auf seiner Kontur. Um die Punkte zu steuern, erstelle zuerst das [Netz](tool-mesh.md).

## Die Bewegungen

| Bewegung | Was sie tut | Bei einem Knochen |
|---|---|---|
| Welle | Kämme laufen über das Objekt, wie bei einer Fahne. | Nicht verfügbar |
| Schweben | Alles bewegt sich zusammen. | Bewegt den Knochen |
| Puls | Es wächst und schrumpft von der Mitte aus, wie beim Atmen. | Skaliert den Knochen |
| Schwingen | Eine Seite bleibt still und die andere schwingt, gebogen wie Gras. | Dreht den Knochen |

## Die Optionen

- **Stärke:** wie weit, in Seiteneinheiten. Bei einem Knochen ist Schwingen in Grad und Puls in Prozent.
- **Zyklen:** wie oft es sich in den gewählten Bildern wiederholt.
- **Wellen:** wie viele Wellen in die Breite des Objekts passen.
- **Richtung:** wohin es sich auf der Seite bewegt; 0 ist rechts und 90 unten. Die stille Seite liegt eine Vierteldrehung im Uhrzeigersinn davon: Bei Bewegung nach unten ist es links, nach rechts unten, nach links oben, und nach oben rechts.
- **Eine Seite bleibt still:** Die Welle wächst von dieser Seite aus, wie eine Fahne an ihrem Mast.
- **Erstes Bild, Letztes Bild:** der zu füllende Abschnitt. Vorhandene Schlüssel werden ersetzt.
- **Schlüssel alle:** wie oft ein Schlüssel gesetzt wird. Weniger Schlüssel sind leichter zu bearbeiten, und die Bilder dazwischen werden interpoliert.
- **Zu den vorhandenen Schlüsseln hinzufügen:** legt es darüber, sodass etwas zugleich schweben und wogen kann.

## Schleifen

Jede Bewegung kehrt an ihren Anfang zurück. Über eine ganze Schleifenanimation schaltet sie **Schließen** in der Zeitleiste ein, sodass sie ohne Sprung läuft, egal wie weit die Schlüssel auseinanderliegen.
