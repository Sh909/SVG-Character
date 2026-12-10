# Skeletter og binding

Et dokument kan have flere uafhængige skeletter. I **redigeringstilstand** tegner du og bygger dem med [værktøjet Knogle](tool-bone.md); i **positur-tilstand** (`Ctrl+Tab`) sætter du dem i positur med [værktøjet Positur](tool-pose.md). En positur ændrer aldrig tegningen, og Skelet ▸ Nulstil bindeposition bringer alt tilbage.

## Stiv binding

Til dele, der ikke bøjer, såsom en underarm.

Med Markeringsværktøj markerer du objekterne eller grupperne, Shift+klik på knoglen, og tryk derefter på `Ctrl+P` (Skelet ▸ Bind til knogle), eller brug panelet [Knogler](panel-bones.md). Løsn fra knogle frigiver dem.

Flyt først rotationscentret til leddet: se [Markeringsværktøj](tool-select.md).

## Blød binding

Til én sammenhængende form, såsom en hel arm eller en hale.

Markér formen og tryk på `Ctrl+Alt+P` (Skelet ▸ Bind blødt til skelet). Alle knogler i den markerede knogles skelet, eller i det eneste, bøjer den. Vægtene er automatiske, efter afstanden til knoglerne i hvile, så redigering af tegningen aldrig ødelægger dem, og der kræves ingen ekstra knuder.

## Godt at vide

- Positurer og nøgler gemmes i forhold til hvilepositionen, så flytning eller retning af en knogle i redigeringstilstand efter animering slår igennem på hver nøgle.
- Ophævelse af en gruppe bundet til en knogle binder i stedet hvert af dens børn.
- SVG-eksport skriver, hvad du ser, i positur i positur-tilstand. Selve skelettet gemmes i `.chrproj`-projektet.
- Projekter gemt af ældre versioner konverteres ved åbning og ser ens ud. Når de er gemt igen, åbner de ikke længere i de ældre versioner.
