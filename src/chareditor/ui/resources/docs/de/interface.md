# Die Oberfläche

## Die Teile des Fensters

- **Menüs**, ganz oben: siehe [Menüs](menus.md).
- **Befehlsleiste**, darunter: die häufigsten Befehle als Schaltflächen.
- **Werkzeugsteuerungsleiste**, darunter: die Optionen des aktuellen Werkzeugs. Sie wechselt mit dem Werkzeug.
- **Werkzeugkasten**, links: alle [Werkzeuge](tool-select.md).
- **Leinwand**, in der Mitte: die Seite, auf einem Schachbrett, das Transparenz darstellt.
- **Angedockte Bedienfelder**, rechts, als Registerkarten.
- **Palette**, unter der Leinwand: Klicke auf eine Farbe, um die Füllung der Auswahl zu setzen, und Shift+Klick für ihre Kontur. Das durchgestrichene Feld bedeutet keine. Mit einem ausgewählten Verlaufsstopp färbt sie den Stopp.
- **Zeitleiste**, unten: siehe [Zeitleiste](panel-timeline.md).
- **Statusleiste**, ganz unten: Füllung und Kontur der Auswahl, die aktuelle Ebene, Meldungen, die Cursorposition und ein bearbeitbares Zoomfeld.

Blende die Leisten über Ansicht ▸ Ein-/Ausblenden ein oder aus.

## Auf der Leinwand bewegen

| Aktion | Wie |
|---|---|
| Ansicht verschieben | Mit der mittleren Maustaste ziehen, oder Leertaste + ziehen |
| Vergrößern oder verkleinern | Mausrad, oder `+` und `-` |
| Zoom auf Auswahl, Zeichnung, Seite | `3`, `4`, `5` |
| Zoom 1:1, Seite zentrieren | `1`, `Ctrl+4` |

## Die Leertaste und die Pfeiltasten

Die **Leertaste** spielt die Animation ab oder pausiert sie. Halte sie gedrückt und ziehe auf der Leinwand, um die Ansicht zu verschieben: Loslassen nach dem Ziehen spielt nichts ab.

**Links** und **Rechts** gehen zum vorherigen und nächsten Schlüsselbild, **Ctrl+Links** und **Ctrl+Rechts** zum vorherigen und nächsten Bild. Aber woran du gerade arbeitest, geht vor:

- Mit der [Auswahl](tool-select.md) und ausgewählten Objekten bewegen die reinen Pfeiltasten diese. Hebe die Auswahl mit `Esc` auf, um die Pfeile auf der Zeitleiste zu nutzen.
- Mit einem [Netzwerkzeug](tool-mesh.md) und ausgewählten Punkten verschieben die reinen Pfeiltasten diese.
- Beim Tippen eines [Textes](tool-text.md) bewegen sie den Cursor, und die Leertaste tippt ein Leerzeichen.
- In einem Zahlen- oder Textfeld bearbeiten sie dieses Feld; drücke die Eingabetaste oder klicke auf die Leinwand, um abzuschließen.
- Während eines Ziehens, oder während `G`, `R`, `S` oder `E` auf einen Knochen wirken, tun sie nichts, damit sich das Bild nicht mittendrin ändert.

## Zusatztasten beim Ziehen

- **Shift** behält die Proportionen (Formen, Skalierungsgriffe) oder rastet Winkel auf 15° ein (Drehung, Polygone, der Stift).
- **Ctrl** zeichnet Formen von ihrer Mitte aus und beschränkt Bewegungen auf eine Achse.

## Das Kontextmenü

Klicke mit der rechten Maustaste auf ein Objekt: Es wird ausgewählt, sofern es nicht schon zur Auswahl gehört, und ein Menü bietet Ausschneiden, Kopieren, Einfügen, An Ort und Stelle einfügen, Duplizieren, Löschen, Gruppieren, Gruppierung aufheben, die Reihenfolge im Stapel, Spiegeln, Drehen, Exportieren…, Pfad sowie Beschneidung und Maske, dazu das Binden, wenn das Dokument ein Skelett hat. Ein Rechtsklick auf die leere Leinwand öffnet das Menü der Auswahl, oder Einfügen und Alles auswählen, wenn nichts ausgewählt ist.

Das funktioniert mit den meisten Werkzeugen, aber nicht beim Tippen eines Textes oder Zeichnen mit dem Stift. Das Werkzeug Zoom verkleinert stattdessen, und die Werkzeuge Knochen und Pose zeigen das Menü des angeklickten Knochens.

## Bedienfelder

Schließe ein Bedienfeld über das × auf seiner Registerkarte, oder über seine Titelleiste, wenn es allein oder schwebend ist, und öffne es über sein Menü wieder. Ziehe den Trenner zwischen Bedienfeldern, um ihre Größe zu ändern, auch um die Zeitleiste höher oder niedriger zu machen. Ziehe eine Registerkarte, um ein Bedienfeld woandershin zu verschieben. Die App merkt sich, welche Bedienfelder offen sind, und ihre Größen.

## Einrasten

Schalte es mit der Magnet-Schaltfläche rechts in der Werkzeugsteuerungsleiste oder mit `%` ein und aus. Der Pfeil neben der Schaltfläche und Ansicht ▸ Einrasten wählen, woran eingerastet wird: Raster, Knoten, Objektkanten, Begrenzungsrahmen und Seite.

Bewegen, Skalieren, Zeichnen von Formen, Stiftklicks und das Ziehen von Knoten oder Griffen rasten ein. Punkte gehen vor Kanten, eine orange Markierung zeigt das Ziel, und das Raster zählt nur, solange es sichtbar ist. Der Abstand wird in den [Einstellungen](panel-preferences.md) festgelegt.

## Rückgängig

Fast alles lässt sich mit `Ctrl+Z` rückgängig machen und mit `Ctrl+Shift+Z` oder `Ctrl+Y` wiederholen. Ein ganzes Ziehen ist ein Schritt, ebenso mehrere aufeinanderfolgende Pfeiltastendrücke.
