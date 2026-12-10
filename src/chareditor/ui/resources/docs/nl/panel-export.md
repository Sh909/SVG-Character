# Exporteren

Open het met `Ctrl+Shift+E` voor het tabblad Afbeelding, of `Ctrl+Shift+X` voor het tabblad Animatie. Ook Exporteren… in het rechtermuisknopmenu opent het. Het exporteert wat het document toont: de pose, het frame en de netten.

## Het gebied

Zoals in Inkscape kiezen de knoppen wat geëxporteerd wordt:

- **Pagina**.
- **Tekening:** alles wat zichtbaar is.
- **Selectie:** de geselecteerde objecten. Dit is niet te kiezen zonder selectie, en het paneel openen met geselecteerde objecten begint hierop.
- **Aangepast:** de getallen **X, Y, W, H**. Een getal typen schakelt hiernaar.

**Alleen geselecteerde objecten** verbergt al het andere, ook binnen een groter gebied.

## Tabblad Afbeelding

- **Schaal:** pixels per documenteenheid. **Grootte** toont het resultaat in pixels.
- **Formaat:** PNG, WebP (verliesvrij) of SVG (vector).
- **Achtergrond:** Transparant, Wit, Zwart of Aangepast…. Een SVG heeft er geen.
- **Bestand**, **Bladeren…** en **Exporteren**.

## Tabblad Animatie

Vink een of meer animaties aan; de actieve is aan het begin aangevinkt.

- **Eerste frame, Laatste frame:** het bereik.
- **Afbeeldingen:** hoeveel er uit het bereik genomen worden, gelijkmatig verdeeld; Alle neemt elk frame. De regel eronder somt de frames en de snelheid op. Geanimeerde bestanden en sheets spelen op de snelheid die de duur behoudt. Een lusanimatie laat het einde van het bereik weg, zodat de lus niet hapert; een die één keer speelt, houdt het eerste en laatste frame.
- Het **gebied**. In een animatie omvatten Tekening en Selectie de tekening in elk frame, zodat die niet springt; alleen Aangepast toont getallen.
- **Formaat:** zie hieronder.
- **Schaal**.
- **Binnenmarge:** transparante pixels rond de tekening, als het gebied aangepast wordt.
- **Afstand, Kolommen:** de ruimte tussen de cellen van een sheet, en hoeveel naast elkaar. Auto maakt het ongeveer vierkant.
- **Achtergrond**.
- **Map, Bestandsnaam** en **Exporteren**.

## Formaten

| Formaat | Wat het schrijft |
|---|---|
| GIF (256 kleuren) | Eén geanimeerd bestand per animatie. Het heeft geen zachte transparantie, dus kies een achtergrond voor schone randen. |
| APNG (volledig alfa) | Eén geanimeerd bestand, met volledige kleur en transparantie. Het wordt opgeslagen als `.png`, dat elke viewer opent: een APNG is een PNG die beweegt. Een sheet in dezelfde map krijgt dezelfde naam, dus geef elk een eigen map. |
| WebP (klein bestand) | Eén geanimeerd bestand, verliesvrij, met volledige kleur en transparantie. |
| PNG-frames | Eén PNG per afbeelding. |
| SVG-frames | Eén vectorbestand per afbeelding. |
| Sheet + Godot | Eén sprite sheet per animatie en een `.tres`, een SpriteFrames-resource voor Godot 4 met elke animatie, de fps en de lus. Houd de PNG's ernaast, en gebruik hem in een AnimatedSprite2D. |
| Sheet + Unity | Eén sprite sheet per animatie met de `.png.meta`, geïmporteerd als Sprite (Multiple) en al versneden, met het draaipunt in het midden. Selecteer de sprites en sleep ze naar de scène om een clip te maken. |
| Sheet + JSON | Een sprite sheet met "JSON Hash"-gegevens van TexturePacker, die Phaser en de meeste engine-importeurs lezen. |

Bestandsnamen en mappen volgen het project tot je ze wijzigt. Het resultaat, of waarom het mislukte, staat onder aan het tabblad.
