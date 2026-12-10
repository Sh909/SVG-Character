# Soubory SVG

## Otevření a import

- **Soubor ▸ Otevřít…** otevře `.svg` jako nový neuložený dokument.
- **Soubor ▸ Importovat…** přidá jednu skupinu na vrstvu SVG do aktuální vrstvy.

Plynulý text, text na cestě, obrázky, filtry, vzorky, značky a čárkování nejsou podporovány: přeskočí se a uvedou se ve varování. Text s více styly převezme první.

## Export

Panel [Exportovat](panel-export.md) zapisuje standardní SVG, s vrstvami a typy uzlů Inkscape, takže může putovat tam a zpět s Inkscape. Zapisuje, co vidíte, v póze v režimu pózy. Texty jsou prvky `<text>`, nebo obrysy, je-li zapnuto „Exportovat text jako cesty“ v [Předvolbách](panel-preferences.md).

## Ohnuté přechody

Žádný přechod SVG nemůže sledovat křivku. Přechod ohnutý [sítí](tool-mesh.md) se proto zapisuje jako tenké jednobarevné pruhy uvnitř ořezu, asi 80 KB na tvar, což může být při velkém přiblížení trochu vidět. Přechod, který síť nechá v klidu, zůstane skutečným přechodem.
