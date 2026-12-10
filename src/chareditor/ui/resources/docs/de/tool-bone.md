# Knochen

Tastenkürzel: `J`.

Baut Skelette. Siehe [Skelette und Bindung](guide-skeleton.md) dazu, wie sie mit der Zeichnung arbeiten.

## Mit der Maus

- **Ziehe**, um einen Knochen zu erzeugen. Von der Spitze eines Knochens entsteht ein verbundenes Kind; anderswo ein Kind des ausgewählten Knochens oder, ohne ausgewählten Knochen, der erste Knochen eines neuen Skeletts.
- **Ziehe einen Knochen**, um ihn zu bewegen, und **Alt+Ziehen an seiner Spitze** ändert Richtung und Länge. Shift rastet auf 15° ein, und Knochen rasten an Pivots ein.
- Ein Knochen, der nicht an der Spitze seines Elternteils beginnt, zeigt eine gestrichelte Linie zu dieser Spitze, wie in Blender, damit du siehst, woran er hängt.

## Tasten

Mit einem ausgewählten Knochen:

| Taste | Was sie tut |
|---|---|
| `G` | Bewegt den Knochen mit dem Zeiger. Bei eingeschaltetem Einrasten haftet sein Kopf am Schwanz eines anderen Knochens, und ein Klick dort macht ihn zu dessen verbundenem Kind. |
| `R` | Fragt, ob um den Kopf oder den Schwanz gedreht wird, und dreht ihn dann mit dem Zeiger. Shift rastet auf 15° ein. |
| `S` | Ändert seine Länge. |
| `E` | Extrudiert einen neuen Knochen aus seiner Spitze. |
| `Shift+D` | Dupliziert ihn mit seinen Kindern. |
| `Alt+F` | Lässt ihn in die andere Richtung zeigen. |
| `Delete` | Entfernt ihn mit seinen Kindern. |

Während `G`, `R`, `S` oder `E` laufen, tippe einen Wert (Abstand, Grad, Faktor oder Länge) und drücke `X` oder `Y`, um eine Achse zu sperren; `Backspace` korrigiert. Klick oder `Enter` bestätigt; `Esc` oder Rechtsklick bricht ab. Jedes ist ein Rückgängig-Schritt.

## Das Kontextmenü

Rechtsklick auf einen Knochen:

- **Elternteil entfernen:** Er wird ein Wurzelknochen und bleibt, wo er ist.
- **Mit Elternteil verbinden:** bewegt seinen Kopf zum Schwanz des Elternteils.
- **Elternteil festlegen:** jeder Knochen des Skeletts, der nicht sein eigenes Kind ist; er bleibt, wo er ist.
- **Bewegen (G), Drehen (R), Länge (S), Extrudieren (E), Duplizieren (Shift+D)**.
- **Unterteilen:** eine Kette auf derselben Linie. Gebundene Zeichnung und Schlüssel bleiben beim ersten Stück.
- **Richtung wechseln (Alt+F)**.
- **Symmetrisieren (.L / .R):** spiegelt einen `.L` oder `.R` genannten Knochen und seine Kinder am ersten Wurzelknochen. Führe es nach dem Bearbeiten einer Seite erneut aus.
- **Umbenennen…** und **Knochen löschen**.
