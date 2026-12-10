# Eksporter

Åpne det med `Ctrl+Shift+E` for fanen Bilde, eller `Ctrl+Shift+X` for fanen Animasjon. Eksporter… i høyreklikkmenyen åpner det også. Det eksporterer det dokumentet viser: posituren, bildet og nettene.

## Området

Som i Inkscape velger knappene hva som eksporteres:

- **Side**.
- **Tegning:** alt som vises.
- **Utvalg:** de valgte objektene. Det kan ikke velges uten utvalg, og åpnes panelet med valgte objekter, starter det der.
- **Egendefinert:** tallene **X, Y, W, H**. Skriver du et tall, byttes det dit.

**Bare valgte objekter** skjuler alt annet, også innenfor et større område.

## Fanen Bilde

- **Skaler:** piksler per dokumentenhet. **Størrelse** viser resultatet i piksler.
- **Format:** PNG, WebP (tapsfri) eller SVG (vektor).
- **Bakgrunn:** Gjennomsiktig, Hvit, Svart eller Egendefinert…. En SVG har ingen.
- **Fil**, **Bla gjennom…** og **Eksporter**.

## Fanen Animasjon

Huk av en eller flere animasjoner; den aktive starter avhuket.

- **Første bilde, Siste bilde:** intervallet.
- **Bilder:** hvor mange som tas fra intervallet, jevnt fordelt; Alle tar hvert bilde. Linjen under viser bildene og hastigheten. Animerte filer og ark spilles med hastigheten som beholder varigheten. En løkkeanimasjon utelater slutten av intervallet, så løkken ikke hakker; en som spilles én gang, beholder første og siste bilde.
- **Området**. I en animasjon omfatter Tegning og Utvalg grafikken i hvert bilde, så den ikke hopper; bare Egendefinert viser tall.
- **Format:** se nedenfor.
- **Skaler**.
- **Indre marg:** gjennomsiktige piksler rundt grafikken, når området tilpasses.
- **Avstand, Kolonner:** mellomrommet mellom cellene i et ark, og hvor mange i bredden. Auto gjør det omtrent kvadratisk.
- **Bakgrunn**.
- **Mappe, Filnavn** og **Eksporter**.

## Formater

| Format | Hva det skriver |
|---|---|
| GIF (256 farger) | Én animert fil per animasjon. Den har ikke myk gjennomsiktighet, så velg en bakgrunn for rene kanter. |
| APNG (full alfa) | Én animert fil, med full farge og gjennomsiktighet. Den lagres som `.png`, som alle visningsprogrammer åpner: en APNG er en PNG som beveger seg. Et ark eksportert til samme mappe får samme navn, så gi hver sin mappe. |
| WebP (liten fil) | Én animert fil, tapsfri, med full farge og gjennomsiktighet. |
| PNG-bilder | Én PNG per bilde. |
| SVG-bilder | Én vektorfil per bilde. |
| Ark + Godot | Ett sprite-ark per animasjon og en `.tres`, en SpriteFrames-ressurs for Godot 4 med hver animasjon, fps og løkke. Behold PNG-filene ved siden av, og bruk den i en AnimatedSprite2D. |
| Ark + Unity | Ett sprite-ark per animasjon med `.png.meta`, importert som Sprite (Multiple) og allerede delt opp, med dreiepunktet i midten. Velg sprites og dra dem inn i scenen for å lage et klipp. |
| Ark + JSON | Et sprite-ark med "JSON Hash"-data fra TexturePacker, som Phaser og de fleste motorers importører leser. |

Filnavn og mapper følger prosjektet til du endrer dem. Resultatet, eller hvorfor det mislyktes, vises nederst på fanen.
