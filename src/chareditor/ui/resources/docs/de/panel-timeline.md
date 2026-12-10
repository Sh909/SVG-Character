# Zeitleiste

Öffne sie mit `Ctrl+Alt+T`. Sie liegt am unteren Fensterrand; ziehe ihre Oberkante, um ihre Höhe zu ändern. Siehe [Animation](guide-animation.md) dazu, wie Schlüssel funktionieren.

## Erste Reihe: die Animation

- Die Liste wählt die Animation, was in den Posenmodus wechselt. **(keine: freie Pose)** kehrt zur freien Pose jedes Skeletts zurück.
- **Neu, Duplizieren, Umbenennen, Löschen**.
- **fps:** Bilder pro Sekunde.
- **Bilder:** wie lang sie ist.
- **Schleife:** Sie beginnt am Ende von vorn.
- **Schließen:** Die letzten Schlüssel jeder Spur gehen in die ersten über, sodass eine Schleife keinen Schlüssel zum Zurückkehren braucht und die Kurve weich durch die Nahtstelle läuft.

## Zweite Reihe: abspielen und Schlüssel setzen

- Die Schaltflächen für erstes, vorheriges, nächstes und letztes Bild, **Abspielen** (`Space`) und **Bild**. `Ctrl+Left` und `Ctrl+Right` gehen durch die Bilder, `Left` und `Right` durch die Schlüsselbilder.
- **Knochen anzeigen:** blendet die Knochen auf der Leinwand aus, damit die Figur oder das Animierte ohne sie zu sehen ist (`Ctrl+Shift+H`).
- **Automatische Schlüssel:** Das Posieren eines Knochens setzt einen Schlüssel im aktuellen Bild. Ausgeschaltet bleiben Änderungen bis **Schlüssel (K)** offen, und der Wechsel zu einem anderen Bild verwirft sie.
- **Einblenden, Ausblenden:** setzen ab diesem Bild einen Schlüssel für sichtbare oder ausgeblendete ausgewählte Objekte.
- **+ Schlüsselbild:** markiert dieses Bild als Schlüsselbild.
- **Sperre ◀, Sperre ▶:** Ein Schlüssel zwischen zwei Schlüsselbildern setzt zuerst einen Schlüssel auf die Spur im vorherigen oder nächsten Schlüsselbild mit dem, was sie dort zeigte, sodass sich die Posen der Schlüsselbilder nicht ändern.

## Die Reihen

Jeder animierte Knochen und jede animierte Eigenschaft hat eine Reihe. Eine „⇄“-Reihe ist eine Umschaltgruppe, eine „◐“-Reihe eine animierte Eigenschaft und eine „▦“-Reihe ein Netz.

- **Klicke auf ein Bild**, um dorthin zu gehen, und ziehe zum Durchfahren.
- **Ziehe einen Schlüssel**, um ihn zu bewegen. `Delete` entfernt den ausgewählten Schlüssel.
- **Schlüssel zeigen, wie sie weitergehen:** Rauten sind linear, abgerundete Quadrate glatt (mit Punkt: TCB), Kreise sanft und Quadrate Schritte.
- **Rechtsklick auf einen Schlüssel** wählt seine Interpolation, mit TCB-Einstellungen… für Spannung, Kontinuität und Neigung, oder Schlüssel löschen.

## Das Lineal

Schlüsselbilder sind Dreiecke auf dem Lineal, mit einer gestrichelten Linie quer durch die Reihen.

- **Doppelklicke auf eines**, um es umzubenennen.
- **Ziehe eines**, um das Timing zu ändern: siehe [Animation](guide-animation.md).
- **Rechtsklick auf das Lineal** fügt eines hinzu, und Rechtsklick auf eines bietet Umbenennen…, Aktiv, In Bild duplizieren…, Schlüsselbild löschen sowie Schlüsselbild und seine Schlüssel löschen.
