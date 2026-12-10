# Eerste stappen

Character Editor maakt SVG-assets voor videogames, zoals personages, voorwerpen en interface-elementen, en animeert ze met 2D-botten. De indeling lijkt op die van Inkscape en de sneltoetsen blijven hetzelfde, dus wie Inkscape gebruikt voelt zich meteen thuis.

## Je eerste geanimeerde personage

1. **Teken de delen.** Druk op `R` voor het gereedschap [Rechthoek](tool-shapes.md) en sleep op de pagina, daarna op `E` voor de Ellips. Klik op een kleur in het palet onderaan om de selectie te vullen, en Shift+klik om de lijn in te stellen.
2. **Groepeer wat samen beweegt.** Druk op `S` voor de [Selector](tool-select.md), selecteer enkele objecten, klik er met de rechtermuisknop op en kies Groeperen.
3. **Bouw een skelet.** Druk op `J` voor het gereedschap [Bot](tool-bone.md) en sleep van het ene gewricht naar het volgende. Slepen vanaf de punt van een bot maakt een verbonden kind.
4. **Bind de tekening.** Selecteer met de Selector een deel, Shift+klik op het bot en druk op `Ctrl+P`. Zie [Skeletten en binding](guide-skeleton.md).
5. **Animeer.** Druk in de [Tijdlijn](panel-timeline.md) op Nieuw. Ga naar een frame en sleep met het gereedschap [Pose](tool-pose.md) (`O`) een bot: met Automatische sleutel aan komt daar een sleutel. Druk op Afspelen om te kijken.
6. **Of genereer de beweging.** Selecteer een object en gebruik Animatie ▸ Beweging genereren… voor een [golf, zweven, een puls of zwaaien](guide-motion.md), zonder sleutels uit te rekenen.
7. **Exporteer.** Druk op `Ctrl+Shift+X` voor het paneel [Exporteren](panel-export.md): een GIF, frames of een sprite sheet voor Godot of Unity.

Sla je werk op met `Ctrl+S`. Projecten zijn `.chrproj`-bestanden.

## Twee modi

- In de **bewerkingsmodus** teken je en bouw je skeletten.
- In de **pose-modus** (`Ctrl+Tab`) zet je in pose en animeer je. Een pose verandert de tekening nooit: alleen hoe die getoond wordt, en Bindpose herstellen zet alles terug.

Een animatie kiezen in de Tijdlijn schakelt naar de pose-modus. De gereedschappen Pose, Zoom, Meten, Vervormen met net en Contournet werken daar; de andere gaan terug naar de bewerkingsmodus.

## Hoe verder

- [De interface](interface.md): de delen van het venster.
- [Menu's](menus.md): wat elk menu-item doet.
- [Sneltoetsen](shortcuts.md): allemaal op één pagina.
- Zoek met het vak linksboven in dit venster (`Ctrl+F`).
