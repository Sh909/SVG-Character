# Bein

Hurtigtast: `J`.

Bygger skjeletter. Se [Skjeletter og binding](guide-skeleton.md) om hvordan de virker med tegningen.

## Med musen

- **Dra** for å lage et bein. Fra spissen av et bein lages et tilkoblet barn; andre steder et barn av det valgte beinet eller, uten valgt bein, det første beinet i et nytt skjelett.
- **Dra et bein** for å flytte det, og **Alt+dra spissen** for å endre retning og lengde. Shift fester til 15°, og bein festes til dreiepunkter.
- Et bein som ikke starter ved forelderens spiss, viser en stiplet linje til den spissen, som i Blender, så du ser hva det henger på.

## Taster

Med et bein valgt:

| Tast | Hva den gjør |
|---|---|
| `G` | Flytter beinet med pekeren. Med festing på fester hodet seg til halen på et annet bein, og et klikk der gjør det til tilkoblet barn av det beinet. |
| `R` | Spør om det skal roteres rundt hodet eller halen, og roterer det så med pekeren. Shift fester til 15°. |
| `S` | Endrer lengden. |
| `E` | Ekstruderer et nytt bein fra spissen. |
| `Shift+D` | Dupliserer det med barna. |
| `Alt+F` | Får det til å peke motsatt vei. |
| `Delete` | Fjerner det med barna. |

Mens `G`, `R`, `S` eller `E` kjører, skriv en verdi (avstand, grader, faktor eller lengde), og trykk `X` eller `Y` for å låse en akse; `Backspace` retter. Klikk eller `Enter` bekrefter; `Esc` eller høyreklikk avbryter. Hver er ett angresteg.

## Høyreklikkmenyen

Høyreklikk på et bein:

- **Fjern forelder:** det blir et rotbein og blir der det er.
- **Koble til forelder:** flytter hodet til forelderens hale.
- **Angi forelder:** ethvert bein i skjelettet som ikke er sitt eget barn; det blir der det er.
- **Flytt (G), Roter (R), Lengde (S), Ekstruder (E), Dupliser (Shift+D)**.
- **Del opp:** en kjede over samme linje. Bundet tegning og nøkler blir hos det første stykket.
- **Bytt retning (Alt+F)**.
- **Symmetriser (.L / .R):** speiler et bein med navn `.L` eller `.R`, og barna, over det første rotbeinet. Kjør det igjen etter å ha redigert én side.
- **Gi nytt navn…** og **Slett bein**.
