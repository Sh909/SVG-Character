# Exportieren

Öffne es mit `Ctrl+Shift+E` für die Registerkarte Bild, oder `Ctrl+Shift+X` für die Registerkarte Animation. Auch Exportieren… im Kontextmenü öffnet es. Es exportiert, was das Dokument zeigt: die Pose, das Bild und die Netze.

## Der Bereich

Wie in Inkscape wählen die Schaltflächen, was exportiert wird:

- **Seite**.
- **Zeichnung:** alles Sichtbare.
- **Auswahl:** die ausgewählten Objekte. Ohne Auswahl ist sie nicht wählbar, und beim Öffnen des Bedienfelds mit ausgewählten Objekten ist sie voreingestellt.
- **Benutzerdefiniert:** die Zahlen **X, Y, W, H**. Das Eintippen einer Zahl wechselt dorthin.

**Nur ausgewählte Objekte** blendet alles andere aus, auch innerhalb eines größeren Bereichs.

## Registerkarte Bild

- **Skalieren:** Pixel pro Dokumenteinheit. **Größe** zeigt das Ergebnis in Pixeln.
- **Format:** PNG, WebP (verlustfrei) oder SVG (Vektor).
- **Hintergrund:** Transparent, Weiß, Schwarz oder Benutzerdefiniert…. Ein SVG hat keinen.
- **Datei**, **Durchsuchen…** und **Exportieren**.

## Registerkarte Animation

Hake eine oder mehrere Animationen an; die aktive ist zu Beginn angehakt.

- **Erstes Bild, Letztes Bild:** der Bereich.
- **Bilder:** wie viele aus dem Bereich genommen werden, gleichmäßig verteilt; Alle nimmt jedes Bild. Die Zeile darunter listet die Bilder und die Geschwindigkeit. Animierte Dateien und Sheets laufen mit der Geschwindigkeit, die die Dauer erhält. Eine Schleifenanimation lässt das Ende des Bereichs weg, damit die Schleife nicht stockt; eine einmal abgespielte behält ihr erstes und letztes Bild.
- Der **Bereich**. In einer Animation umfassen Zeichnung und Auswahl die Grafik in jedem Bild, damit sie nicht springt; nur Benutzerdefiniert zeigt Zahlen.
- **Format:** siehe unten.
- **Skalieren**.
- **Innenabstand:** transparente Pixel um die Grafik, wenn der Bereich angepasst wird.
- **Abstand, Spalten:** die Lücke zwischen den Zellen eines Sheets, und wie viele nebeneinander. Auto macht es etwa quadratisch.
- **Hintergrund**.
- **Ordner, Dateiname** und **Exportieren**.

## Formate

| Format | Was es schreibt |
|---|---|
| GIF (256 Farben) | Eine animierte Datei je Animation. Es hat keine weiche Transparenz, wähle also einen Hintergrund für saubere Kanten. |
| APNG (voller Alphakanal) | Eine animierte Datei, mit voller Farbe und Transparenz. Sie wird als `.png` gespeichert, das jeder Betrachter öffnet: Ein APNG ist ein PNG, das sich bewegt. Ein Sheet im selben Ordner bekommt denselben Namen, also gib jedem einen eigenen Ordner. |
| WebP (kleine Datei) | Eine animierte Datei, verlustfrei, mit voller Farbe und Transparenz. |
| PNG-Bilder | Ein PNG je Bild. |
| SVG-Bilder | Eine Vektordatei je Bild. |
| Sheet + Godot | Ein Sprite-Sheet je Animation und eine `.tres`, eine SpriteFrames-Ressource für Godot 4 mit jeder Animation, ihren fps und ihrer Schleife. Behalte die PNGs daneben und nutze sie in einem AnimatedSprite2D. |
| Sheet + Unity | Ein Sprite-Sheet je Animation mit seiner `.png.meta`, importiert als Sprite (Multiple) und bereits zerteilt, mit dem Pivot in der Mitte. Wähle die Sprites aus und ziehe sie in die Szene, um einen Clip zu erstellen. |
| Sheet + JSON | Ein Sprite-Sheet mit „JSON Hash“-Daten von TexturePacker, die Phaser und die meisten Engine-Importer lesen. |

Dateinamen und Ordner folgen dem Projekt, bis du sie änderst. Das Ergebnis, oder warum es fehlschlug, erscheint unten auf der Registerkarte.
