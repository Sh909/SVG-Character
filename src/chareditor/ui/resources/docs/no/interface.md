# Grensesnittet

## Delene av vinduet

- **Menyer**, helt øverst: se [Menyer](menus.md).
- **Kommandolinje**, under dem: de vanligste kommandoene som knapper.
- **Verktøykontroll-linje**, under den: alternativene for gjeldende verktøy. Den skifter med verktøyet.
- **Verktøykasse**, til venstre: alle [verktøy](tool-select.md).
- **Lerret**, i midten: siden, på et sjakkbrett som viser gjennomsiktighet.
- **Forankrede paneler**, til høyre, som faner.
- **Palett**, under lerretet: klikk på en farge for å angi utvalgets fyll, Shift+klikk for streken. Den overstrøkne prøven betyr ingen. Med et gradientstopp valgt farger den stoppet.
- **Tidslinje**, nederst: se [Tidslinje](panel-timeline.md).
- **Statuslinje**, helt nederst: utvalgets fyll og strek, gjeldende lag, meldinger, markørposisjonen og et redigerbart zoomfelt.

Vis eller skjul linjene fra Vis ▸ Vis/Skjul.

## Bevege seg på lerretet

| Handling | Hvordan |
|---|---|
| Panorer | Dra med midtre museknapp, eller Mellomrom + dra |
| Zoom inn eller ut | Musehjul, eller `+` og `-` |
| Zoom til utvalg, tegning, side | `3`, `4`, `5` |
| Zoom 1:1, midtstill siden | `1`, `Ctrl+4` |

## Mellomromstasten og piltastene

**Mellomrom** spiller av eller setter animasjonen på pause. Hold den nede og dra på lerretet for å panorere: slipper du etter et drag, spilles ingenting av.

**Venstre** og **Høyre** går til forrige og neste keyframe, og **Ctrl+Venstre** og **Ctrl+Høyre** til forrige og neste bilde. Men det du jobber med, går først:

- Med [Velger](tool-select.md) og valgte objekter flytter piltastene alene dem. Opphev valget med `Esc` for å bruke piltastene på tidslinjen.
- Med et [nettverktøy](tool-mesh.md) og valgte punkter dytter piltastene alene dem.
- Mens du skriver en [tekst](tool-text.md), flytter de markøren, og Mellomrom skriver et mellomrom.
- I et tall- eller tekstfelt redigerer de feltet; trykk Enter eller klikk på lerretet for å avslutte.
- Under et drag, eller mens `G`, `R`, `S` eller `E` virker på et bein, gjør de ingenting, så bildet ikke kan endre seg midtveis.

## Modifikatorer under dra

- **Shift** beholder proporsjoner (former, skaleringshåndtak) eller fester vinkler til 15° (rotasjon, polygoner, pennen).
- **Ctrl** tegner former fra midten og holder flytting til én akse.

## Høyreklikkmenyen

Høyreklikk på et objekt: det velges, med mindre det allerede er med i utvalget, og en meny tilbyr Klipp ut, Kopier, Lim inn, Lim inn på plass, Dupliser, Slett, Grupper, Opphev gruppe, rekkefølgen i stabelen, Speilvend, Roter, Eksporter…, Sti og Beskjæring og maske, pluss binding når dokumentet har et skjelett. Høyreklikk på tomt lerret for menyen til det valgte, eller Lim inn og Velg alt når ingenting er valgt.

Den virker med de fleste verktøy, men ikke mens du skriver en tekst eller tegner med pennen. Verktøyet Zoom zoomer i stedet ut, og verktøyene Bein og Positur viser menyen til beinet du klikket.

## Paneler

Lukk et panel med × på fanen, eller fra tittellinjen når det står alene eller flyter, og åpne det igjen fra menyen. Dra skillelinjen mellom paneler for å endre størrelsen, også for å gjøre tidslinjen høyere eller lavere. Dra en fane for å flytte et panel. Appen husker hvilke paneler som er åpne og størrelsene deres.

## Festing

Slå den på og av med magnetknappen til høyre på verktøykontroll-linjen, eller med `%`. Pilen ved knappen, og Vis ▸ Festing, velger hva det festes til: Rutenett, Noder, Objektkanter, Avgrensningsbokser og Side.

Flytting, skalering, tegning av former, klikk med pennen og dra av noder eller håndtak festes. Punkter går foran kanter, en oransje markør viser målet, og rutenettet teller bare mens det vises. Avstanden angis i [Innstillinger](panel-preferences.md).

## Angre

Nesten alt kan angres med `Ctrl+Z` og gjøres om med `Ctrl+Shift+Z` eller `Ctrl+Y`. Et helt drag er ett steg, og det samme er flere trykk på piltastene etter hverandre.
