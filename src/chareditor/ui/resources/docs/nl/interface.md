# De interface

## De delen van het venster

- **Menu's**, helemaal bovenaan: zie [Menu's](menus.md).
- **Opdrachtenbalk**, daaronder: de meest gebruikte opdrachten als knoppen.
- **Gereedschapsbalk**, daar weer onder: de opties van het huidige gereedschap. Hij wisselt mee met het gereedschap.
- **Gereedschapskist**, links: alle [gereedschappen](tool-select.md).
- **Canvas**, in het midden: de pagina, op een dambord dat transparantie voorstelt.
- **Gekoppelde panelen**, rechts, als tabbladen.
- **Palet**, onder het canvas: klik op een kleur om de vulling van de selectie in te stellen, Shift+klik voor de lijn. Het doorgestreepte staal betekent geen. Met een geselecteerde verloopstop kleurt het de stop.
- **Tijdlijn**, onderaan: zie [Tijdlijn](panel-timeline.md).
- **Statusbalk**, helemaal onderaan: de vulling en lijn van de selectie, de huidige laag, meldingen, de cursorpositie en een bewerkbaar zoomveld.

Toon of verberg de balken via Beeld ▸ Tonen/Verbergen.

## Bewegen over het canvas

| Actie | Hoe |
|---|---|
| Weergave verschuiven | Slepen met de middelste muisknop, of Spatie + slepen |
| In- of uitzoomen | Muiswiel, of `+` en `-` |
| Zoomen op selectie, tekening, pagina | `3`, `4`, `5` |
| Zoom 1:1, pagina centreren | `1`, `Ctrl+4` |

## De spatiebalk en de pijltjestoetsen

**Spatie** speelt de animatie af of pauzeert die. Houd hem ingedrukt en sleep op het canvas om de weergave te verschuiven: loslaten na het slepen speelt niets af.

**Links** en **Rechts** gaan naar het vorige en volgende keyframe, en **Ctrl+Links** en **Ctrl+Rechts** naar het vorige en volgende frame. Maar waar je aan werkt gaat voor:

- Met de [Selector](tool-select.md) en geselecteerde objecten verplaatsen de pijltjes alleen die objecten. Hef de selectie op met `Esc` om de pijltjes op de tijdlijn te gebruiken.
- Met een [netgereedschap](tool-mesh.md) en geselecteerde punten schuiven de pijltjes die punten op.
- Tijdens het typen van een [tekst](tool-text.md) verplaatsen ze de cursor, en Spatie typt een spatie.
- In een getal- of tekstveld bewerken ze dat veld; druk op Enter of klik op het canvas om af te ronden.
- Tijdens het slepen, of terwijl `G`, `R`, `S` of `E` op een bot werken, doen ze niets, zodat het frame niet halverwege verandert.

## Toetsen tijdens het slepen

- **Shift** behoudt de verhoudingen (vormen, schaalgrepen) of lijnt hoeken uit op 15° (rotatie, veelhoeken, de pen).
- **Ctrl** tekent vormen vanuit hun midden en beperkt verplaatsingen tot één as.

## Het rechtermuisknopmenu

Klik met de rechtermuisknop op een object: het wordt geselecteerd, tenzij het al bij de selectie hoort, en een menu biedt Knippen, Kopiëren, Plakken, Op dezelfde plaats plakken, Dupliceren, Verwijderen, Groeperen, Groep opheffen, de volgorde in de stapel, Spiegelen, Draaien, Exporteren…, Pad en Uitsnede en masker, plus binden als het document een skelet heeft. Klik met de rechtermuisknop op een leeg canvas voor het menu van de selectie, of Plakken en Alles selecteren als er niets geselecteerd is.

Het werkt met de meeste gereedschappen, maar niet tijdens het typen van een tekst of tekenen met de pen. Het gereedschap Zoom zoomt in plaats daarvan uit, en de gereedschappen Bot en Pose tonen het menu van het aangeklikte bot.

## Panelen

Sluit een paneel met de × op het tabblad, of via de titelbalk als het alleen staat of zweeft, en open het weer via het menu. Sleep de scheiding tussen panelen om hun grootte te wijzigen, ook om de tijdlijn hoger of lager te maken. Sleep een tabblad om een paneel elders te plaatsen. De app onthoudt welke panelen open zijn en hun grootte.

## Uitlijnhulp

Schakel hem in en uit met de magneetknop rechts op de gereedschapsbalk, of met `%`. De pijl naast de knop, en Beeld ▸ Uitlijnhulp, kiezen waarop uitgelijnd wordt: Raster, Knooppunten, Objectranden, Omsluitende kaders en Pagina.

Verplaatsen, schalen, vormen tekenen, klikken met de pen en het slepen van knooppunten of grepen worden uitgelijnd. Punten gaan voor randen, een oranje markering toont het doel en het raster telt alleen zolang het zichtbaar is. De afstand stel je in bij [Voorkeuren](panel-preferences.md).

## Ongedaan maken

Bijna alles kan ongedaan worden gemaakt met `Ctrl+Z` en opnieuw worden gedaan met `Ctrl+Shift+Z` of `Ctrl+Y`. Een hele sleepbeweging is één stap, en dat geldt ook voor meerdere pijltjesdrukken achter elkaar.
