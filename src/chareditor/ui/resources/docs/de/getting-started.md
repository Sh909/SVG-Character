# Erste Schritte

Character Editor erstellt SVG-Assets für Videospiele, etwa Figuren, Requisiten und Oberflächenelemente, und animiert sie mit 2D-Knochen. Der Aufbau folgt Inkscape, auch die Tastenkürzel bleiben, sodass sich Inkscape-Nutzer sofort zurechtfinden.

## Deine erste animierte Figur

1. **Zeichne die Teile.** Drücke `R` für das Werkzeug [Rechteck](tool-shapes.md) und ziehe auf der Seite, dann `E` für die Ellipse. Klicke auf eine Farbe in der Palette unten, um die Auswahl zu füllen, und Shift+Klick, um ihre Kontur zu setzen.
2. **Gruppiere, was sich zusammen bewegt.** Drücke `S` für die [Auswahl](tool-select.md), wähle einige Objekte aus, klicke mit der rechten Maustaste darauf und wähle Gruppieren.
3. **Baue ein Skelett.** Drücke `J` für das Werkzeug [Knochen](tool-bone.md) und ziehe von einem Gelenk zum nächsten. Ziehen von der Spitze eines Knochens erzeugt ein verbundenes Kind.
4. **Binde die Zeichnung.** Wähle mit der Auswahl ein Teil aus, Shift+Klick auf seinen Knochen und drücke `Ctrl+P`. Siehe [Skelette und Bindung](guide-skeleton.md).
5. **Animiere.** Drücke in der [Zeitleiste](panel-timeline.md) auf Neu. Gehe zu einem Bild und ziehe mit dem Werkzeug [Pose](tool-pose.md) (`O`) einen Knochen: Mit eingeschalteten Automatischen Schlüsseln entsteht dort ein Schlüssel. Drücke Abspielen zum Ansehen.
6. **Oder erzeuge die Bewegung.** Wähle ein Objekt aus und nutze Animation ▸ Bewegung erzeugen… für [Welle, Schweben, Puls oder Schwingen](guide-motion.md), ganz ohne Schlüssel auszurechnen.
7. **Exportiere.** Drücke `Ctrl+Shift+X` für das Bedienfeld [Exportieren](panel-export.md): ein GIF, Einzelbilder oder ein Sprite-Sheet für Godot oder Unity.

Speichere deine Arbeit mit `Ctrl+S`. Projekte sind `.chrproj`-Dateien.

## Zwei Modi

- Im **Bearbeitungsmodus** zeichnest du und baust Skelette.
- Im **Posenmodus** (`Ctrl+Tab`) posierst und animierst du. Das Posieren ändert nie die Zeichnung, nur ihre Darstellung, und Bindepose zurücksetzen stellt alles wieder her.

Wählst du in der Zeitleiste eine Animation, wechselt die App in den Posenmodus. Die Werkzeuge Pose, Zoom, Messen, Netzverformung und Konturnetz funktionieren dort; die anderen kehren in den Bearbeitungsmodus zurück.

## Wie es weitergeht

- [Die Oberfläche](interface.md): die Teile des Fensters.
- [Menüs](menus.md): was jeder Menüeintrag tut.
- [Tastenkürzel](shortcuts.md): alle auf einer Seite.
- Suche über das Feld oben links in diesem Fenster (`Ctrl+F`).
