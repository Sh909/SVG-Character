# Skjeletter og binding

Et dokument kan ha flere uavhengige skjeletter. I **redigeringsmodus** tegner du og bygger dem med [verktøyet Bein](tool-bone.md); i **positur-modus** (`Ctrl+Tab`) setter du dem i positur med [verktøyet Positur](tool-pose.md). En positur endrer aldri tegningen, og Skjelett ▸ Tilbakestill bindeposisjon bringer alt tilbake.

## Stiv binding

For deler som ikke bøyes, som en underarm.

Med Velger velger du objektene eller gruppene, Shift+klikker på beinet og trykker `Ctrl+P` (Skjelett ▸ Bind til bein), eller bruk panelet [Bein](panel-bones.md). Løsne fra bein frigjør dem.

Flytt først rotasjonssenteret til leddet: se [Velger](tool-select.md).

## Myk binding

For én sammenhengende form, som en hel arm eller en hale.

Velg formen og trykk `Ctrl+Alt+P` (Skjelett ▸ Bind mykt til skjelett). Alle beina i skjelettet til det valgte beinet, eller i det eneste, bøyer den. Vektene er automatiske, etter avstanden til beina i hvile, så redigering av tegningen aldri ødelegger dem, og ingen ekstra noder trengs.

## Greit å vite

- Positurer og nøkler lagres i forhold til hvileposituren, så å flytte eller rette et bein i redigeringsmodus etter animering slår igjennom på hver nøkkel.
- Å oppheve en gruppe bundet til et bein binder i stedet hvert av barna.
- SVG-eksport skriver det du ser, i positur i positur-modus. Selve skjelettet lagres i `.chrproj`-prosjektet.
- Prosjekter lagret av eldre versjoner konverteres ved åpning og ser like ut. Når de er lagret på nytt, åpnes de ikke lenger i de eldre versjonene.
