# Animation

Animationen gehören zum Dokument, sodass eine Animation mehrere Skelette bewegen kann, etwa eine Figur und ihre Waffe. Erstelle sie in der [Zeitleiste](panel-timeline.md).

## Schlüssel

Mit eingeschalteten **Automatischen Schlüsseln**, der Standard, setzt das Posieren eines Knochens einen Schlüssel im aktuellen Bild. Ausgeschaltet bleiben Änderungen offen bis Schlüssel einfügen (`K`), das Schlüssel auf den ausgewählten Knochen und die geänderten setzt; der Wechsel zu einem anderen Bild verwirft, was keinen Schlüssel bekam.

Zwischen Schlüsseln wird die Pose interpoliert. Vor dem ersten und nach dem letzten Schlüssel gilt der nächstgelegene. Für eine Schleife, die keinen Schlüssel zum Zurückkehren braucht, schalte **Schließen** in der Zeitleiste ein.

## Interpolation

Rechtsklick auf einen Schlüssel wählt, wie er zum nächsten übergeht:

- **Glatt (begrenzt):** der Standard. Eine glatte Kurve durch die Schlüssel, die nie darüber hinausgeht und daher nicht federt.
- **Glatt (TCB):** eine glatte Kurve, geformt durch Spannung, Kontinuität und Neigung des Schlüssels, von -1 bis 1, in TCB-Einstellungen…. Mit allem auf 0 kann sie etwas über einen Gipfel hinausgehen.
- **Linear, Sanft ein- und ausblenden** oder **Schritt (halten)**.

## Was animiert werden kann

- **Knochen,** mit dem Werkzeug Pose.
- **Netze,** mit den [Netzwerkzeugen](tool-mesh.md): Eine Bewegung setzt einen Schlüssel im aktuellen Bild.
- **Deckkraft und einfache Farben,** für Trefferblitze, Überblendungen und Farbwechsel: Im Posenmodus mit einer Animation setzt das Ändern der Deckkraft, einer einfachen Füllung oder einer einfachen Kontur der ausgewählten Objekte einen Schlüssel im aktuellen Bild, statt die Zeichnung zu ändern. Das gilt für das Bedienfeld, die Palette und die Pipette. Die Deckkraft einer Gruppe multipliziert die von allem darin. Verläufe und „keine Farbe“ werden nicht animiert: Diese Änderungen bearbeiten weiterhin die Zeichnung, wie auch die Konturbreite.
- **Sichtbarkeit und Sprite-Wechsel:** siehe [Sprite-Wechsel und Lip-Sync](guide-swaps.md).

Um Bewegung für dich ausrechnen zu lassen, siehe [Bewegung erzeugen](guide-motion.md).

## Schlüsselbilder

Benannte Markierungen für die Hauptposen einer Animation, etwa Kontakt und Durchgang, wie in Synfig. Sie erscheinen als Dreiecke auf dem Lineal. Füge eines mit **+ Schlüsselbild** hinzu, oder per Rechtsklick auf das Lineal. Ein Schlüsselbild fügt von sich aus keine Schlüssel hinzu. `Left` und `Right` springen zwischen ihnen.

- **Ziehe ein Schlüsselbild, um das Timing zu ändern:** Die Schlüssel in seinem Bild bewegen sich mit, die Schlüssel zwischen ihm und den benachbarten Schlüsselbildern werden zeitlich gedehnt oder gestaucht, ab Bild 0, wenn keines davor liegt, und nach dem letzten Schlüsselbild verschieben sie sich mit. Auf ein Bild gestauchte Schlüssel behalten einen. Inaktive Schlüsselbilder, in Grau, bewegen sich allein.
- **In Bild duplizieren…** setzt auf jede Spur in einem anderen Bild einen Schlüssel mit dem, was das Schlüsselbild zeigt.
- **Sperre ◀ und Sperre ▶,** standardmäßig ein und gemerkt: Ein Schlüssel zwischen zwei Schlüsselbildern setzt zuerst einen Schlüssel auf die Spur im vorherigen oder nächsten Schlüsselbild mit dem, was sie dort zeigte, sodass sich die Posen der Schlüsselbilder nicht ändern.

## Abspielen

Nutze die Schaltfläche Abspielen oder `Space`. `Ctrl+Left` und `Ctrl+Right` gehen durch die Bilder.
