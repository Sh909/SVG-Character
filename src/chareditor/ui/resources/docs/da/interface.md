# Brugerfladen

## Vinduets dele

- **Menuer**, helt øverst: se [Menuer](menus.md).
- **Kommandolinje**, under dem: de mest brugte kommandoer som knapper.
- **Værktøjskontrol-linje**, under den: det aktuelle værktøjs indstillinger. Den skifter med værktøjet.
- **Værktøjskasse**, til venstre: alle [værktøjer](tool-select.md).
- **Lærred**, i midten: siden, på et skakbræt der viser gennemsigtighed.
- **Forankrede paneler**, til højre, som faner.
- **Palet**, under lærredet: klik på en farve for at angive markeringens fyld, Shift+klik for dens streg. Den overstregede prøve betyder ingen. Med et gradientstop markeret farver den stoppet.
- **Tidslinje**, nederst: se [Tidslinje](panel-timeline.md).
- **Statuslinje**, helt nederst: markeringens fyld og streg, det aktuelle lag, beskeder, markørens position og et redigerbart zoomfelt.

Vis eller skjul linjerne fra Vis ▸ Vis/Skjul.

## Bevæg dig rundt på lærredet

| Handling | Hvordan |
|---|---|
| Panorér | Træk med midterste museknap, eller Mellemrum + træk |
| Zoom ind eller ud | Musehjul, eller `+` og `-` |
| Zoom til markering, tegning, side | `3`, `4`, `5` |
| Zoom 1:1, centrer siden | `1`, `Ctrl+4` |

## Mellemrumstasten og piletasterne

**Mellemrum** afspiller eller sætter animationen på pause. Hold den nede og træk på lærredet for at panorere: at slippe efter et træk afspiller ikke.

**Venstre** og **Højre** går til forrige og næste keyframe, og **Ctrl+Venstre** og **Ctrl+Højre** til forrige og næste billede. Men det, du arbejder på, går forud:

- Med [Markeringsværktøj](tool-select.md) og markerede objekter flytter pilene alene dem. Fjern markeringen med `Esc` for at bruge pilene på tidslinjen.
- Med et [netværktøj](tool-mesh.md) og markerede punkter skubber pilene alene dem.
- Mens du skriver en [tekst](tool-text.md), flytter de markøren, og Mellemrum skriver et mellemrum.
- I et tal- eller tekstfelt redigerer de feltet; tryk på Enter eller klik på lærredet for at afslutte.
- Under et træk, eller mens `G`, `R`, `S` eller `E` virker på en knogle, gør de intet, så billedet ikke kan skifte midt i.

## Ændringstaster under træk

- **Shift** bevarer proportioner (former, skaleringshåndtag) eller fastgør vinkler til 15° (rotation, polygoner, pennen).
- **Ctrl** tegner former fra deres centrum og holder flytninger til én akse.

## Højreklikmenuen

Højreklik på et objekt: det markeres, medmindre det allerede er med i markeringen, og en menu tilbyder Klip, Kopiér, Sæt ind, Sæt ind på stedet, Duplikér, Slet, Gruppér, Ophæv gruppering, rækkefølgen i stakken, Vend, Drej, Eksportér…, Sti og Beskæring og maske, plus binding når dokumentet har et skelet. Højreklik på tomt lærred for menuen for det markerede, eller Sæt ind og Markér alt, når intet er markeret.

Den virker med de fleste værktøjer, men ikke mens du skriver en tekst eller tegner med pennen. Værktøjet Zoom zoomer i stedet ud, og værktøjerne Knogle og Positur viser menuen for den klikkede knogle.

## Paneler

Luk et panel med × på fanen, eller fra titellinjen når det står alene eller flyder, og åbn det igen fra dets menu. Træk i skillelinjen mellem paneler for at ændre størrelsen, også for at gøre tidslinjen højere eller lavere. Træk i en fane for at flytte et panel. Appen husker, hvilke paneler der er åbne, og deres størrelser.

## Fastgørelse

Slå den til og fra med magnetknappen til højre på værktøjskontrol-linjen, eller med `%`. Pilen ved knappen, og Vis ▸ Fastgørelse, vælger, hvad der fastgøres til: Gitter, Knoder, Objektkanter, Afgrænsningsbokse og Side.

Flytning, skalering, tegning af former, klik med pennen og træk i knuder eller håndtag fastgøres. Punkter går forud for kanter, en orange markør viser målet, og gitteret tæller kun, mens det vises. Afstanden angives i [Indstillinger](panel-preferences.md).

## Fortryd

Næsten alt kan fortrydes med `Ctrl+Z` og gentages med `Ctrl+Shift+Z` eller `Ctrl+Y`. Et helt træk er ét trin, og det samme er flere tryk på piletasterne i træk.
