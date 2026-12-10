# Animation

Animationer hører til dokumentet, så én animation kan bevæge flere skeletter, såsom en figur og dens våben. Opret dem i [Tidslinje](panel-timeline.md).

## Nøgler

Med **Automatisk nøgle** slået til, som er standard, får en knogle i positur nøgle i det aktuelle billede. Slået fra afventer ændringer indtil Indsæt nøgle (`K`), der sætter nøgle på den markerede knogle og de ændrede; går du til et andet billede, droppes det, der ikke fik nøgle.

Mellem nøgler interpoleres posituren. Før den første nøgle og efter den sidste holdes den nærmeste. For en løkke, der ikke behøver en nøgle for at komme tilbage, slå **Luk** til i Tidslinje.

## Interpolation

Højreklik på en nøgle for at vælge, hvordan den fortsætter til den næste:

- **Blød (begrænset):** standarden. En blød kurve gennem nøglerne, der aldrig går forbi dem, så den ikke hopper.
- **Blød (TCB):** en blød kurve formet af nøglens spænding, kontinuitet og hældning, fra -1 til 1, i TCB-indstillinger…. Med alle på 0 kan den gå lidt forbi en top.
- **Lineær, Blød ind og ud** eller **Trin (hold)**.

## Hvad der kan animeres

- **Knogler,** med værktøjet Positur.
- **Net,** med [netværktøjerne](tool-mesh.md): en flytning sætter nøgle i det aktuelle billede.
- **Dækkevne og ensfarvede farver,** til skadeblink, toninger og farveskift: i positur-tilstand med en animation sætter en ændring af dækkevne, et ensfarvet fyld eller en ensfarvet streg på de markerede objekter nøgle i det aktuelle billede, i stedet for at ændre tegningen. Det gælder panelet, paletten og pipetten. En gruppes dækkevne multiplicerer alt, hvad den indeholder. Gradienter og "ingen maling" animeres ikke: de ændringer redigerer stadig tegningen, ligesom stregbredde.
- **Synlighed og sprite-skift:** se [Sprite-skift og lip-sync](guide-swaps.md).

For at få bevægelsen regnet ud for dig, se [Generér bevægelse](guide-motion.md).

## Keyframes

Navngivne mærker for en animations hovedpositurer, såsom kontakt og passage, som i Synfig. De vises som trekanter på linealen. Tilføj en med **+ Keyframe**, eller ved at højreklikke på linealen. En keyframe tilføjer ikke selv nøgler. `Left` og `Right` hopper mellem dem.

- **Træk i en keyframe for at ændre timingen:** nøglerne i dens billede flytter med, nøglerne mellem den og nabokeyframes strækkes eller presses sammen i tid, fra billede 0 når der ikke er nogen før, og efter den sidste keyframe forskydes de med den. Nøgler presset sammen på ét billede beholder én. Inaktive keyframes, i gråt, flytter sig alene.
- **Duplikér til billede…** sætter nøgle på hvert spor i et andet billede med det, keyframen viser.
- **Lås ◀ og Lås ▶,** slået til som standard og husket: en nøgle mellem to keyframes sætter først nøgle på sporet i forrige eller næste keyframe med det, det viste dér, så keyframes' positurer ikke ændres.

## Afspilning

Brug knappen Afspil eller `Space`. `Ctrl+Left` og `Ctrl+Right` går gennem billederne.
