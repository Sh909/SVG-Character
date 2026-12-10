# Sprite-Wechsel und Lip-Sync

## Sichtbarkeitsschlüssel

Wähle Objekte in [Ebenen und Objekte](panel-layers.md) aus und drücke **Einblenden** oder **Ausblenden** in der Zeitleiste, um sie ab dem aktuellen Bild umzuschalten. Vor dem ersten Sichtbarkeitsschlüssel eines Objekts erscheint es so, wie die Zeichnung es speichert.

## Umschaltgruppen

Der einfachere Weg, Sprites zu wechseln, etwa Mundformen, offene und geschlossene Hände oder Augen.

1. Lege die Varianten des Teils in eine Gruppe.
2. Nutze Objekt ▸ Umschaltgruppe, oder klicke im Bedienfeld Ebenen mit der rechten Maustaste darauf. Sie zeigt dann nur ein Kind; die anderen sind im Bedienfeld ausgegraut.
3. Wähle das gezeigte Kind per Rechtsklick ▸ In der Umschaltung zeigen im Bedienfeld Ebenen, oder mit Objekt ▸ Nächstes Kind der Umschaltung (`Alt+.`) und Vorheriges Kind der Umschaltung (`Alt+,`), auf der Gruppe oder einem ihrer Kinder.

Im Posenmodus mit einer Animation setzt jede Änderung einen Schlüssel im aktuellen Bild, in einer „⇄“-Reihe der Zeitleiste; halte den Zeiger über einen Schlüssel, um das gezeigte Kind zu sehen. Andernfalls ändert sie das Kind, das die Gruppe standardmäßig zeigt. Knochen, Beschneidungen und Export funktionieren wie bei jeder Gruppe.

## Lip-Sync

Animation ▸ Lip-Sync importieren…:

1. Wähle die Umschaltgruppe des Mundes aus.
2. Öffne eine Papagayo-Datei `.pgo` oder eine Rhubarb-Lip-Sync-Datei (`.tsv`, `.xml`, `.json`). Rhubarb erzeugt automatisch eine aus einer `.wav`.
3. Eine Tabelle zeigt jedes Phonem mit dem zugehörigen Mund, nach Namen ausgefüllt, ohne Unterscheidung der Groß-/Kleinschreibung; `rest`, `X` und `closed` zählen als dieselbe Form. Ändere beliebige davon, oder wähle „vorherigen Mund behalten“.

Die Schlüssel beginnen beim gewählten Bild, standardmäßig dem aktuellen, und ersetzen die Schlüssel der Gruppe in diesem Abschnitt. Die Animation wächst bei Bedarf. Der Ton wird nicht abgespielt.
