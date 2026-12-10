# Knogle

Genvej: `J`.

Bygger skeletter. Se [Skeletter og binding](guide-skeleton.md) om, hvordan de virker med tegningen.

## Med musen

- **Træk** for at lave en knogle. Fra en knogles spids laves et forbundet barn; andre steder et barn af den markerede knogle eller, uden markeret knogle, den første knogle i et nyt skelet.
- **Træk i en knogle** for at flytte den, og **Alt+træk i dens spids** for at ændre retning og længde. Shift fastgør til 15°, og knogler fastgøres til omdrejningspunkter.
- En knogle, der ikke starter ved forælderens spids, viser en stiplet linje til den spids, som i Blender, så du kan se, hvad den hænger på.

## Taster

Med en knogle markeret:

| Tast | Hvad den gør |
|---|---|
| `G` | Flytter knoglen med markøren. Med fastgørelse slået til hæfter dens hoved sig til en anden knogles hale, og et klik dér gør den til forbundet barn af den knogle. |
| `R` | Spørger, om der skal drejes om hovedet eller halen, og drejer den så med markøren. Shift fastgør til 15°. |
| `S` | Ændrer dens længde. |
| `E` | Ekstruderer en ny knogle fra dens spids. |
| `Shift+D` | Duplikerer den med dens børn. |
| `Alt+F` | Får den til at pege den anden vej. |
| `Delete` | Fjerner den med dens børn. |

Mens `G`, `R`, `S` eller `E` kører, skriv en værdi (afstand, grader, faktor eller længde), og tryk på `X` eller `Y` for at låse en akse; `Backspace` retter. Klik eller `Enter` bekræfter; `Esc` eller højreklik annullerer. Hver er ét fortryd-trin.

## Højreklikmenuen

Højreklik på en knogle:

- **Fjern forælder:** den bliver en rodknogle og bliver, hvor den er.
- **Forbind til forælder:** flytter dens hoved til forælderens hale.
- **Angiv forælder:** enhver knogle i skelettet, der ikke er dens eget barn; den bliver, hvor den er.
- **Flyt (G), Drej (R), Længde (S), Ekstrudér (E), Duplikér (Shift+D)**.
- **Underinddel:** en kæde over samme linje. Bundet tegning og nøgler bliver hos det første stykke.
- **Skift retning (Alt+F)**.
- **Symmetrisér (.L / .R):** spejler en knogle navngivet `.L` eller `.R`, og dens børn, over den første rodknogle. Kør den igen efter redigering af én side.
- **Omdøb…** og **Slet knogle**.
