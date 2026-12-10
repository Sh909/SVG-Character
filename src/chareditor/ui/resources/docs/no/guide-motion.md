# Generer bevegelse

Animasjon ▸ Generer bevegelse… setter nøkler for en bevegelse på de valgte objektene eller det valgte beinet, så ingen punkter må regnes ut for hånd. Velg først en animasjon i [Tidslinje](panel-timeline.md). Det er ett angresteg.

Et objekt uten nett får ett med 16 punkter på konturen. For å styre punktene, lag først [nettet](tool-mesh.md).

## Bevegelsene

| Bevegelse | Hva den gjør | På et bein |
|---|---|---|
| Bølge | Topper løper over objektet, som på et flagg. | Ikke tilgjengelig |
| Svev | Alt beveger seg sammen. | Flytter beinet |
| Puls | Det vokser og krymper fra midten, som pusting. | Skalerer beinet |
| Sving | Den ene siden står stille og den andre svinger, buet som gress. | Roterer beinet |

## Alternativene

- **Mengde:** hvor langt, i sideenheter. På et bein er Sving i grader og Puls i prosent.
- **Sykluser:** hvor mange ganger det gjentas i de valgte bildene.
- **Bølger:** hvor mange bølger som får plass i objektets bredde.
- **Retning:** hvor det beveger seg på siden; 0 er høyre og 90 er ned. Den stille siden er en kvart omdreining med klokken fra den: ved bevegelse ned er det venstre, mot høyre bunnen, mot venstre toppen, og opp er det høyre.
- **Den ene siden står stille:** bølgen vokser fra den siden, som et flagg på stangen.
- **Første bilde, Siste bilde:** strekningen som skal fylles. Eksisterende nøkler erstattes.
- **Nøkkel hver:** hvor ofte en nøkkel settes. Færre nøkler er lettere å redigere, og bildene imellom interpoleres.
- **Legg til de eksisterende nøklene:** legger det oppå, så noe kan sveve og bølge samtidig.

## Løkker

Hver bevegelse kommer tilbake dit den startet. Over en hel løkkeanimasjon slår den på **Lukk** i Tidslinje, så den gjentas uten hopp, uansett hvor langt det er mellom nøklene.
