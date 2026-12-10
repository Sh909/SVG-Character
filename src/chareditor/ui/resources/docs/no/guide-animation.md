# Animasjon

Animasjoner hører til dokumentet, så én animasjon kan bevege flere skjeletter, som en figur og våpenet. Lag dem i [Tidslinje](panel-timeline.md).

## Nøkler

Med **Automatisk nøkkel** på, som er standard, setter en positur på et bein nøkkel i gjeldende bilde. Av venter endringer til Sett inn nøkkel (`K`), som setter nøkkel på det valgte beinet og de endrede; går du til et annet bilde, droppes det som ikke fikk nøkkel.

Mellom nøkler interpoleres posituren. Før første nøkkel og etter siste holdes den nærmeste. For en løkke som ikke trenger en nøkkel for å komme tilbake, slå på **Lukk** i Tidslinje.

## Interpolasjon

Høyreklikk på en nøkkel for å velge hvordan den fortsetter til den neste:

- **Myk (begrenset):** standarden. En myk kurve gjennom nøklene som aldri går forbi dem, så den ikke spretter.
- **Myk (TCB):** en myk kurve formet av nøkkelens spenning, kontinuitet og helling, fra -1 til 1, i TCB-innstillinger…. Med alle på 0 kan den gå litt forbi en topp.
- **Lineær, Myk inn og ut** eller **Steg (hold)**.

## Hva som kan animeres

- **Bein,** med verktøyet Positur.
- **Nett,** med [nettverktøyene](tool-mesh.md): en flytting setter nøkkel i gjeldende bilde.
- **Dekkevne og ensfargede farger,** for skadeglimt, toninger og fargeskift: i positur-modus med en animasjon setter en endring av dekkevne, et ensfarget fyll eller en ensfarget strek på de valgte objektene nøkkel i gjeldende bilde, i stedet for å endre tegningen. Det gjelder panelet, paletten og pipetten. Dekkevnen til en gruppe multipliserer alt den inneholder. Gradienter og "ingen maling" animeres ikke: de endringene redigerer fortsatt tegningen, som strekbredde.
- **Synlighet og sprite-bytte:** se [Sprite-bytte og lip-sync](guide-swaps.md).

For å få bevegelsen regnet ut for deg, se [Generer bevegelse](guide-motion.md).

## Keyframes

Navngitte merker for hovedposituren i en animasjon, som kontakt og passering, som i Synfig. De vises som trekanter på linjalen. Legg til en med **+ Keyframe**, eller ved å høyreklikke på linjalen. En keyframe legger ikke til nøkler selv. `Left` og `Right` hopper mellom dem.

- **Dra en keyframe for å endre timingen:** nøklene i bildet flytter med, nøklene mellom den og nabokeyframes strekkes eller presses sammen i tid, fra bilde 0 når det ikke er noen før, og etter siste keyframe forskyves de med den. Nøkler presset sammen på ett bilde beholder én. Inaktive keyframes, i grått, flytter seg alene.
- **Dupliser til bilde…** setter nøkkel på hvert spor i et annet bilde med det keyframen viser.
- **Lås ◀ og Lås ▶,** på som standard og husket: en nøkkel mellom to keyframes setter først nøkkel på sporet i forrige eller neste keyframe med det det viste der, så keyframenes positurer ikke endres.

## Avspilling

Bruk knappen Spill av eller `Space`. `Ctrl+Left` og `Ctrl+Right` går gjennom bildene.
