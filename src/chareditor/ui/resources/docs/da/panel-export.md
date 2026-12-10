# Eksportér

Åbn det med `Ctrl+Shift+E` for fanen Billede, eller `Ctrl+Shift+X` for fanen Animation. Eksportér… i højreklikmenuen åbner det også. Det eksporterer, hvad dokumentet viser: posituren, billedet og nettene.

## Området

Som i Inkscape vælger knapperne, hvad der eksporteres:

- **Side**.
- **Tegning:** alt, der vises.
- **Markering:** de markerede objekter. Den kan ikke vælges uden markering, og åbnes panelet med markerede objekter, starter det på den.
- **Tilpasset:** tallene **X, Y, W, H**. Skrives et tal, skiftes dertil.

**Kun markerede objekter** skjuler alt andet, også inden for et større område.

## Fanen Billede

- **Skalér:** pixels pr. dokumentenhed. **Størrelse** viser resultatet i pixels.
- **Format:** PNG, WebP (tabsfri) eller SVG (vektor).
- **Baggrund:** Gennemsigtig, Hvid, Sort eller Tilpasset…. En SVG har ingen.
- **Fil**, **Gennemse…** og **Eksportér**.

## Fanen Animation

Sæt flueben ved en eller flere animationer; den aktive starter med flueben.

- **Første billede, Sidste billede:** intervallet.
- **Billeder:** hvor mange der tages fra intervallet, jævnt fordelt; Alle tager hvert billede. Linjen nedenunder viser billederne og hastigheden. Animerede filer og ark afspilles med den hastighed, der bevarer varigheden. En løkkeanimation udelader intervallets slutning, så løkken ikke hakker; en, der afspilles én gang, beholder sit første og sidste billede.
- **Området**. I en animation omfatter Tegning og Markering grafikken i hvert billede, så den ikke hopper; kun Tilpasset viser tal.
- **Format:** se nedenfor.
- **Skalér**.
- **Indre margen:** gennemsigtige pixels omkring grafikken, når området tilpasses.
- **Afstand, Kolonner:** mellemrummet mellem et arks celler, og hvor mange i bredden. Auto gør det cirka kvadratisk.
- **Baggrund**.
- **Mappe, Filnavn** og **Eksportér**.

## Formater

| Format | Hvad det skriver |
|---|---|
| GIF (256 farver) | Én animeret fil pr. animation. Den har ingen blød gennemsigtighed, så vælg en baggrund for rene kanter. |
| APNG (fuld alfa) | Én animeret fil, med fuld farve og gennemsigtighed. Den gemmes som `.png`, som alle fremvisere åbner: en APNG er en PNG, der bevæger sig. Et ark eksporteret til samme mappe får samme navn, så giv hver sin mappe. |
| WebP (lille fil) | Én animeret fil, tabsfri, med fuld farve og gennemsigtighed. |
| PNG-billeder | Én PNG pr. billede. |
| SVG-billeder | Én vektorfil pr. billede. |
| Ark + Godot | Ét sprite-ark pr. animation og en `.tres`, en SpriteFrames-ressource til Godot 4 med hver animation, dens fps og løkke. Behold PNG-filerne ved siden af, og brug den i en AnimatedSprite2D. |
| Ark + Unity | Ét sprite-ark pr. animation med dets `.png.meta`, importeret som Sprite (Multiple) og allerede skåret op, med omdrejningspunktet i midten. Markér sprites og træk dem ind i scenen for at lave et klip. |
| Ark + JSON | Et sprite-ark med "JSON Hash"-data fra TexturePacker, som Phaser og de fleste motorers importører læser. |

Filnavne og mapper følger projektet, indtil du ændrer dem. Resultatet, eller hvorfor det mislykkedes, vises nederst på fanen.
