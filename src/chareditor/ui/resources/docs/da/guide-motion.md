# Generér bevægelse

Animation ▸ Generér bevægelse… sætter nøgler for en bevægelse på de markerede objekter eller den markerede knogle, så intet punkt skal regnes ud i hånden. Vælg først en animation i [Tidslinje](panel-timeline.md). Det er ét fortryd-trin.

Et objekt uden net får et med 16 punkter på sin kontur. For at styre punkterne, lav først [nettet](tool-mesh.md).

## Bevægelserne

| Bevægelse | Hvad den gør | På en knogle |
|---|---|---|
| Bølge | Kamme løber hen over objektet, som på et flag. | Ikke tilgængelig |
| Svæv | Alt bevæger sig sammen. | Flytter knoglen |
| Puls | Det vokser og skrumper fra centrum, som vejrtrækning. | Skalerer knoglen |
| Sving | Den ene side står stille, og den anden svinger, buet som græs. | Drejer knoglen |

## Indstillingerne

- **Mængde:** hvor langt, i sideenheder. På en knogle er Sving i grader og Puls i procent.
- **Cykler:** hvor mange gange det gentages i de valgte billeder.
- **Bølger:** hvor mange bølger der er plads til i objektets bredde.
- **Retning:** hvorhen det bevæger sig på siden; 0 er højre og 90 er ned. Den stille side er en kvart omdrejning med uret derfra: ved bevægelse ned er det venstre, mod højre bunden, mod venstre toppen, og op er det højre.
- **Den ene side står stille:** bølgen vokser fra den side, som et flag på sin stang.
- **Første billede, Sidste billede:** det stykke, der skal fyldes. Eksisterende nøgler erstattes.
- **Nøgle hver:** hvor ofte der sættes en nøgle. Færre nøgler er nemmere at redigere, og billederne imellem interpoleres.
- **Føj til de eksisterende nøgler:** lægger det ovenpå, så noget kan svæve og bølge på samme tid.

## Løkker

Enhver bevægelse vender tilbage til, hvor den begyndte. Over en hel løkkeanimation slår den **Luk** til i Tidslinje, så den gentages uden spring, uanset hvor langt der er mellem nøglerne.
