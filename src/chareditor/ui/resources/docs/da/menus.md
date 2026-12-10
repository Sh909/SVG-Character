# Menuer

Hvert punkt i hver menu. Paneler, som en menu åbner, har deres egen side.

## Filer

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Ny | `Ctrl+N` | Starter et tomt projekt. |
| Åbn… | `Ctrl+O` | Åbner et `.chrproj`-projekt, eller en `.svg` som et nyt, ikke-gemt dokument. |
| Gem | `Ctrl+S` | Gemmer projektet. |
| Gem som… | `Ctrl+Shift+S` | Gemmer projektet under et andet navn. |
| Importér… | `Ctrl+I` | Føjer en SVG til dokumentet, med én gruppe pr. SVG-lag. Se [SVG-filer](guide-svg.md). |
| Eksportér… | `Ctrl+Shift+E` | Åbner panelet [Eksportér](panel-export.md) på fanen Billede. |
| Eksportér animation… | `Ctrl+Shift+X` | Åbner panelet Eksportér på fanen Animation. |
| Dokumentegenskaber… | `Ctrl+Shift+D` | Åbner [Dokumentegenskaber](panel-document.md). |
| Afslut | `Ctrl+Q` | Lukker appen og spørger først om ikke-gemte ændringer. |

## Rediger

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Fortryd | `Ctrl+Z` | Fortryder det sidste trin. |
| Annuller fortryd | `Ctrl+Shift+Z` | Gentager det (`Ctrl+Y` virker også). |
| Klip | `Ctrl+X` | Kopierer markeringen og sletter den. |
| Kopiér | `Ctrl+C` | Kopierer markeringen. |
| Sæt ind | `Ctrl+V` | Sætter ind, lidt væk fra originalen. |
| Sæt ind på stedet | `Ctrl+Alt+V` | Sætter ind, hvor originalen var. |
| Duplikér | `Ctrl+D` | Kopierer markeringen lige over sig selv. |
| Slet | `Del` | Sletter markeringen (`Backspace` virker også). |
| Markér alt | `Ctrl+A` | Markerer alle objekter, der hverken er skjulte eller låste, i alle lag. |
| Fjern markering | | Markerer intet (`Esc` med Markeringsværktøj). |
| Tilpas side til markering | `Ctrl+Shift+R` | Tilpasser siden til markeringen, eller til tegningen hvis intet er markeret. |
| Indstillinger… | `Ctrl+Shift+P` | Åbner [Indstillinger](panel-preferences.md). |
| Tillad AI-forbindelse | | Lader en AI redigere det åbne dokument. Se [AI og kommandolinje](ai-and-cli.md). |

## Vis

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Zoom ▸ Zoom ind | `+` | Zoomer ind. |
| Zoom ▸ Zoom ud | `-` | Zoomer ud. |
| Zoom ▸ Zoom 1:1 | `1` | Én dokumentenhed er én skærmpixel. |
| Zoom ▸ Zoom til markering | `3` | Passer markeringen ind i visningen. |
| Zoom ▸ Zoom til tegning | `4` | Passer hele tegningen ind i visningen. |
| Zoom ▸ Zoom til side | `5` | Passer siden ind i visningen. |
| Zoom ▸ Centrer side | `Ctrl+4` | Centrerer siden uden at zoome. |
| Vis/Skjul ▸ Kommandolinje | | Viser eller skjuler kommandolinjen. |
| Vis/Skjul ▸ Værktøjskontrol-linje | | Viser eller skjuler værktøjets indstillinger. |
| Vis/Skjul ▸ Værktøjskasse | | Viser eller skjuler værktøjerne. |
| Vis/Skjul ▸ Linealer | `Ctrl+R` | Viser eller skjuler linealerne. |
| Vis/Skjul ▸ Palet | | Viser eller skjuler farverne. |
| Vis/Skjul ▸ Statuslinje | | Viser eller skjuler statuslinjen. |
| Sidegitter | `#` | Viser eller skjuler gitteret. |
| Fastgørelse ▸ Aktivér fastgørelse | `%` | Slår [fastgørelse](interface.md) til og fra. |
| Fastgørelse ▸ Gitter | | Fastgør til gitteret, mens det vises. |
| Fastgørelse ▸ Knoder | | Fastgør til stiernes knuder. |
| Fastgørelse ▸ Objektkanter | | Fastgør til omrids. |
| Fastgørelse ▸ Afgrænsningsbokse | | Fastgør til boksenes hjørner, midtpunkter og centre. |
| Fastgørelse ▸ Side | | Fastgør til siden. |

## Lag

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Lag og objekter… | `Ctrl+Shift+L` | Åbner [Lag og objekter](panel-layers.md). |
| Tilføj lag | `Ctrl+Shift+N` | Tilføjer et lag. |
| Omdøb lag… | | Omdøber det aktuelle lag. |
| Duplikér aktuelt lag | | Kopierer det aktuelle lag med indhold. |

## Objekt

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Lag og objekter… | `Ctrl+Shift+L` | Åbner det panel. |
| Fyld og streg… | `Ctrl+Shift+F` | Åbner [Fyld og streg](panel-fill-stroke.md). |
| Tekst og skrifttype… | `Ctrl+Shift+T` | Åbner [Tekst og skrifttype](panel-text.md). |
| Transformér… | `Ctrl+Shift+M` | Åbner [Transformér](panel-transform.md). |
| Juster og fordel… | `Ctrl+Shift+A` | Åbner [Juster og fordel](panel-align.md). |
| Gruppér | `Ctrl+G` | Lægger de markerede objekter i en gruppe. |
| Ophæv gruppering | `Ctrl+Shift+G` | Opløser de markerede grupper (`Ctrl+U` virker også). |
| Skiftegruppe | | Får en gruppe til at vise ét barn ad gangen. Se [Sprite-skift](guide-swaps.md). |
| Næste barn i skiftet | `Alt+.` | Viser det næste barn. |
| Forrige barn i skiftet | `Alt+,` | Viser det forrige barn. |
| Beskæring ▸ Angiv beskæring | | Viser kun det, der er inden i det øverste objekt. Se [Beskæring og maske](guide-clip-mask.md). |
| Beskæring ▸ Frigiv beskæring | | Lægger beskæringen tilbage i tegningen. |
| Maske ▸ Angiv maske | | Bruger det øverste objekts lysstyrke som dækkevne. |
| Maske ▸ Frigiv maske | | Lægger masken tilbage i tegningen. |
| Hæv til toppen | `Home` | Lægger markeringen over alt i dens lag. |
| Hæv | `PgUp` | Hæver den ét trin. |
| Sænk | `PgDown` | Sænker den ét trin. |
| Sænk til bunden | `End` | Lægger den under alt i dens lag. |
| Drej 90° med uret | `Ctrl+]` | Drejer den med uret. |
| Drej 90° mod uret | `Ctrl+[` | Drejer den mod uret. |
| Vend vandret | `H` | Spejler den fra venstre til højre. |
| Vend lodret | `V` | Spejler den fra top til bund. |

## Sti

Alt dette forklares i [Stier og booleske operationer](guide-paths.md).

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Objekt til sti | `Ctrl+Shift+C` | Gør former og tekster til redigerbare stier. |
| Streg til sti | `Ctrl+Alt+C` | Gør en streg til en fyldt form. |
| Forening | `Ctrl++` | Forener objekterne til ét. |
| Forskel | `Ctrl+-` | Skærer det øverste objekt ud af det nedenunder. |
| Skæring | `Ctrl+*` | Beholder det, de har til fælles. |
| Udelukkelse | `Ctrl+^` | Beholder det, de ikke har til fælles. |
| Division | `Ctrl+/` | Skærer objekterne nedenunder i fyldte stykker langs det øverste. |
| Klip sti | `Ctrl+Alt+/` | Deler deres omrids langs det øverste. |
| Kombiner | `Ctrl+K` | Samler objekter i én sti. |
| Del op | `Ctrl+Shift+K` | Lægger hver delsti i sin egen sti. |
| Forenkl | `Ctrl+L` | Fjerner knuder og beholder skarpe hjørner. |
| Vend om | | Vender stiens retning. |

## Tekst

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Tekst og skrifttype… | `Ctrl+Shift+T` | Åbner [Tekst og skrifttype](panel-text.md). |

## Skelet

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Positur-tilstand | `Ctrl+Tab` | Skifter mellem redigering og positur. |
| Vis knogler | `Ctrl+Shift+H` | Viser eller skjuler knoglerne. |
| Bind til knogle | `Ctrl+P` | Får de markerede objekter til at følge den markerede knogle. Se [Skeletter og binding](guide-skeleton.md). |
| Bind blødt til skelet | `Ctrl+Alt+P` | Får skelettets knogler til at bøje en form. |
| Løsn fra knogle | | Frigiver de markerede objekter. |
| Nulstil bindeposition | | Sætter knoglerne tilbage i hvile. |
| Knogler… | `Ctrl+Shift+J` | Åbner panelet [Knogler](panel-bones.md). |

## Animation

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Afspil / Pause | `Space` | Afspiller eller sætter animationen på pause. Holdes den nede og trækkes på lærredet, panoreres der. |
| Forrige billede | `Ctrl+Left` | Går ét billede tilbage. |
| Næste billede | `Ctrl+Right` | Går ét billede frem. |
| Indsæt nøgle | `K` | Sætter nøgle på den markerede knogle og de ændrede. |
| Automatisk nøgle | | Sætter nøgle på hver positur, mens du laver den. |
| Tilføj keyframe | | Markerer dette billede som keyframe. Se [Animation](guide-animation.md). |
| Forrige keyframe | `Left` | Går til keyframen før. Se [Brugerfladen](interface.md) om, hvornår et værktøj bruger pilene. |
| Næste keyframe | `Right` | Går til keyframen efter. |
| Lås forrige keyframe | | Beholder det, keyframen før viser, når der sættes nøgler efter den. |
| Lås næste keyframe | | Beholder det, keyframen efter viser, når der sættes nøgler før den. |
| Generér bevægelse… | | Sætter nøgler for bølge, svæven, puls eller svingning. Se [Generér bevægelse](guide-motion.md). |
| Importér lip-sync… | | Sætter nøgler på en mund fra en Papagayo- eller Rhubarb-fil. Se [Sprite-skift](guide-swaps.md). |
| Tidslinje… | `Ctrl+Alt+T` | Åbner [Tidslinje](panel-timeline.md). |

## Hjælp

| Punkt | Genvej | Hvad det gør |
|---|---|---|
| Dokumentation | | Åbner dette vindue. |
| Om | | Fortæller, hvad programmet er. |
