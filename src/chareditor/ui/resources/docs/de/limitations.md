# Bekannte Einschränkungen

## Netze

- Beschneidungen und Masken biegen sich nicht.
- Die Konturbreite bleibt konstant.
- Anwenden lehnt einen gebogenen Verlauf ab.
- Umkehren, Vereinfachen und Zerlegen verwerfen das Netz: Wende es vorher an.
- Das Werkzeug Knoten bearbeitet Knoten in Ruhelage.
- Netzpunkte können Knochen noch nicht folgen.

## Knochen

- Bei weicher Bindung quetschen Biegungen über etwa 120° die Form.
- Verläufe, Beschneidungen und Masken biegen sich nicht mit weichen Knochen, und die Konturbreite bleibt konstant.
- Es gibt keine manuellen Gewichte und noch keine inverse Kinematik.
- Die Beschneidung einer Gruppe folgt keinem gebundenen Kind, das sich von der Gruppe entfernt.
- Das Drehen von Knochen mit ungleichmäßig skalierten Eltern kann sie scheren.

## Animation

- Es gibt keine Zwiebelschalen und keine Bézier-Griffe für Übergänge.
- Schlüssel werden einzeln bearbeitet.
- Verläufe werden nicht animiert.
- Die Deckkraft einer Gruppe multipliziert jedes Element, sodass sich überlappende Stücke beim Überblenden durchscheinen.
- Das Bedienfeld Ebenen graut Umschaltkinder nach dem gespeicherten Kind aus, nicht dem animierten.
- Der Lip-Sync-Ton wird nicht abgespielt.

## Dateien

- Der SVG-Import überspringt Fließtext, Bilder, Filter, Muster, Marker und Strichelungen und meldet es.
- Ein GIF hat keine weiche Transparenz.
- Der Unity-Export erzeugt zerteilte Sprites, aber noch keinen AnimationClip.

## Bearbeiten

- Es gibt keine Scherungsgriffe; nutze [Transformieren](panel-transform.md).
- Verbinden funktioniert nur bei zwei Endknoten desselben Pfades.
- Die Konturfarbe wird im Bedienfeld als einfache Farbe bearbeitet.
- Einfügen versetzt die Kopie, statt am Cursor einzufügen.
